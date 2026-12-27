"""PostgreSQL connection, schema migration, and synthetic catalog seeding."""

from __future__ import annotations

from collections.abc import Generator
import hashlib
import json
import os
import secrets
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from threading import Event, Lock, Thread
from time import monotonic, sleep
from typing import Any, ContextManager, Mapping, Protocol, TypedDict
from urllib.parse import urlsplit

from psycopg import Connection
from psycopg.rows import DictRow, dict_row
from psycopg_pool import ConnectionPool
from psycopg.types.json import Jsonb

from copilot.config import store_today
from copilot.logs import (
    EventSink,
    append_event_record,
    build_event_record,
    redact_value,
    summarize_records,
)
from copilot.safety import mask_pii
from copilot.store import (
    _SUPPORTED_REASONS,
    _TICKET_CATEGORIES,
    _TICKET_PRIORITIES,
    OperationFailure,
    Order,
    OrderItem,
    Product,
    Refund,
    RefundCheck,
    RefundSuccess,
    Store,
    Ticket,
    TicketSuccess,
    _mask_order_phone,
    _normalize_reason,
    _reason_allowed_for_category,
    normalize_order_id,
)

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
_DEFAULT_MIGRATIONS_DIR = _PROJECT_ROOT / "migrations"
_DEFAULT_DATA_DIR = _PROJECT_ROOT / "data"


class _Pool(Protocol):
    def connection(self) -> ContextManager[Any]: ...


class RuntimeState(Protocol):
    def lock_thread(self, thread_id: str) -> ContextManager[None]: ...

    def mark_thread_active(self, thread_id: str) -> None: ...

    def thread_is_active(self, thread_id: str) -> bool: ...

    def get_pending_actions(
        self,
        thread_id: str,
    ) -> list[dict[str, Any]] | None: ...

    def set_pending_actions(
        self,
        thread_id: str,
        actions: list[dict[str, Any]],
    ) -> None: ...

    def list_pending_actions(self) -> list[tuple[str, list[dict[str, Any]]]]: ...

    def clear_pending_actions(self, thread_id: str) -> None: ...

    def create_staff_session(self, token: str, ttl_seconds: int) -> None: ...

    def valid_staff_session(self, token: str) -> bool: ...

    def revoke_staff_session(self, token: str) -> None: ...


class ThreadBusyError(TimeoutError):
    """Raised when another request holds a conversation's distributed lock."""


class _LazyConnectionPool(ConnectionPool[DictRow]):
    def __init__(self, database_url: str) -> None:
        self._start_lock = Lock()
        self._started = False
        super().__init__(
            conninfo=database_url,
            min_size=1,
            max_size=4,
            kwargs={"row_factory": dict_row, "prepare_threshold": None},
            open=False,
        )

    @contextmanager
    def connection(
        self,
        timeout: float | None = None,
    ) -> Generator[Connection[DictRow], None, None]:
        if not self._started:
            with self._start_lock:
                if not self._started:
                    super().open(wait=False)
                    self._started = True
        with super().connection(timeout=timeout) as connection:
            yield connection

    def close(self, timeout: float = 5.0) -> None:
        if self._started:
            super().close(timeout=timeout)


class _CatalogRefundContext(TypedDict):
    order_id: str
    status: str
    delivered_on: str | None
    sku: str
    qty: int
    price: int
    category: str


def create_runtime_pool(
    database_url: str,
) -> _LazyConnectionPool:
    """Create a small lazy pool using the configured pooled Neon URL."""
    if not database_url.strip():
        raise RuntimeError("DATABASE_URL is required for database mode.")
    return _LazyConnectionPool(database_url)


def get_migration_database_url() -> str:
    """Require the direct Neon URL for explicit migration and seed commands."""
    database_url = os.environ.get("DATABASE_URL_UNPOOLED", "").strip()
    if not database_url:
        raise RuntimeError(
            "DATABASE_URL_UNPOOLED is required for database maintenance."
        )
    hostname = urlsplit(database_url).hostname
    if hostname is not None and "-pooler" in hostname.casefold():
        raise RuntimeError(
            "Database maintenance requires the direct, non-pooled URL."
        )
    return database_url


def _read_records(path: Path) -> list[dict[str, Any]]:
    records: Any = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(records, list) or any(
        not isinstance(record, dict) for record in records
    ):
        raise ValueError(f"{path} must contain a JSON array of objects.")
    return records


def apply_migrations(
    connection: Any,
    migrations_dir: str | Path = _DEFAULT_MIGRATIONS_DIR,
) -> list[str]:
    """Apply ordered SQL migrations once and reject edits to applied files."""
    root = Path(migrations_dir)
    if not root.is_dir():
        raise FileNotFoundError(f"Migration directory does not exist: {root}")

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version TEXT PRIMARY KEY,
            checksum TEXT NOT NULL,
            applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
        """
    )
    applied_versions: list[str] = []
    for migration_path in sorted(root.glob("*.sql")):
        version = migration_path.stem
        migration_sql = migration_path.read_text(encoding="utf-8")
        checksum = hashlib.sha256(migration_sql.encode("utf-8")).hexdigest()
        existing = connection.execute(
            "SELECT checksum FROM schema_migrations WHERE version = %s",
            (version,),
        ).fetchone()
        if existing is not None:
            if _column(existing, "checksum", 0) != checksum:
                raise RuntimeError(
                    f"Migration checksum mismatch for {version}."
                )
            continue

        with connection.transaction():
            connection.execute(migration_sql, prepare=False)
            connection.execute(
                """
                INSERT INTO schema_migrations (version, checksum)
                VALUES (%s, %s)
                """,
                (version, checksum),
            )
        applied_versions.append(version)
    return applied_versions


def seed_catalog(
    connection: Any,
    data_dir: str | Path = _DEFAULT_DATA_DIR,
) -> dict[str, int]:
    """Seed supplied JSON records without replacing existing catalog rows."""
    root = Path(data_dir)
    orders = _read_records(root / "orders.json")
    products = _read_records(root / "products.json")

    product_rows = [
        (
            index,
            str(product["sku"]),
            str(product["name"]),
            str(product["category"]),
            int(product["price"]),
            bool(product["in_stock"]),
        )
        for index, product in enumerate(products)
    ]
    order_rows = [
        (
            str(order["order_id"]).upper(),
            str(order["customer_name"]),
            str(order["phone"]),
            str(order["area"]),
            str(order.get("note") or ""),
            str(order["status"]),
            str(order["placed_on"]),
            (
                str(order["delivered_on"])
                if order.get("delivered_on") is not None
                else None
            ),
            int(order["delivery_fee"]),
            int(order["total"]),
        )
        for order in orders
    ]
    item_rows = [
        (
            str(order["order_id"]).upper(),
            item_index,
            str(item["sku"]),
            int(item["qty"]),
            int(item["price"]),
        )
        for order in orders
        for item_index, item in enumerate(order["items"])
    ]

    with connection.transaction():
        with connection.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO products
                    (source_order, sku, name, category, price, in_stock)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (sku) DO NOTHING
                """,
                product_rows,
            )
            cursor.executemany(
                """
                INSERT INTO orders
                    (order_id, customer_name, phone, area, note, status,
                     placed_on, delivered_on, delivery_fee, total)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (order_id) DO NOTHING
                """,
                order_rows,
            )
            cursor.executemany(
                """
                INSERT INTO order_items
                    (order_id, source_order, sku, qty, price)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (order_id, sku) DO NOTHING
                """,
                item_rows,
            )

    return {
        "orders": len(order_rows),
        "products": len(product_rows),
        "order_items": len(item_rows),
    }


def _column(row: Any, name: str, index: int) -> Any:
    if isinstance(row, Mapping):
        return row[name]
    return row[index]


class InMemoryRuntimeState:
    """Thread-safe state adapter for local use and isolated offline tests."""

    def __init__(self) -> None:
        self.pending_actions: dict[str, list[dict[str, Any]]] = {}
        self.pending_actions_lock = Lock()
        self.staff_sessions: dict[str, float] = {}
        self.staff_sessions_lock = Lock()
        self._thread_locks: dict[str, Lock] = {}
        self._thread_locks_guard = Lock()

    @contextmanager
    def lock_thread(self, thread_id: str) -> Generator[None, None, None]:
        with self._thread_locks_guard:
            thread_lock = self._thread_locks.setdefault(thread_id, Lock())
        with thread_lock:
            yield

    def thread_is_active(self, thread_id: str) -> bool:
        with self._thread_locks_guard:
            thread_lock = self._thread_locks.get(thread_id)
            return thread_lock is not None and thread_lock.locked()

    def get_pending_actions(
        self,
        thread_id: str,
    ) -> list[dict[str, Any]] | None:
        with self.pending_actions_lock:
            actions = self.pending_actions.get(thread_id)
            return None if actions is None else list(actions)

    def mark_thread_active(self, thread_id: str) -> None:
        with self.pending_actions_lock:
            self.pending_actions.setdefault(thread_id, [])

    def set_pending_actions(
        self,
        thread_id: str,
        actions: list[dict[str, Any]],
    ) -> None:
        with self.pending_actions_lock:
            self.pending_actions[thread_id] = list(actions)

    def list_pending_actions(self) -> list[tuple[str, list[dict[str, Any]]]]:
        with self.pending_actions_lock:
            return [
                (thread_id, list(actions))
                for thread_id, actions in self.pending_actions.items()
            ]

    def clear_pending_actions(self, thread_id: str) -> None:
        with self.pending_actions_lock:
            self.pending_actions.pop(thread_id, None)

    def create_staff_session(self, token: str, ttl_seconds: int) -> None:
        expires_at = datetime.now(timezone.utc).timestamp() + ttl_seconds
        with self.staff_sessions_lock:
            now = datetime.now(timezone.utc).timestamp()
            for session_token, expiry in list(self.staff_sessions.items()):
                if expiry <= now:
                    self.staff_sessions.pop(session_token, None)
            self.staff_sessions[token] = expires_at

    def valid_staff_session(self, token: str) -> bool:
        now = datetime.now(timezone.utc).timestamp()
        with self.staff_sessions_lock:
            expires_at = self.staff_sessions.get(token)
            if expires_at is None:
                return False
            if expires_at <= now:
                self.staff_sessions.pop(token, None)
                return False
            return True

    def revoke_staff_session(self, token: str) -> None:
        with self.staff_sessions_lock:
            self.staff_sessions.pop(token, None)


class PostgresRuntimeState:
    """Durable approval/session state and leased locks shared by API instances."""

    def __init__(
        self,
        pool: _Pool,
        *,
        lock_timeout_seconds: float = 30,
        lock_lease_seconds: int = 120,
    ) -> None:
        self._pool = pool
        self._lock_timeout_seconds = lock_timeout_seconds
        self._lock_lease_seconds = lock_lease_seconds

    @contextmanager
    def lock_thread(self, thread_id: str) -> Generator[None, None, None]:
        owner_token = secrets.token_urlsafe(24)
        deadline = monotonic() + self._lock_timeout_seconds
        while True:
            with self._pool.connection() as connection:
                acquired = connection.execute(
                    """
                    INSERT INTO thread_locks
                        (thread_id, owner_token, lease_expires_at)
                    VALUES (%s, %s, now() + (%s * interval '1 second'))
                    ON CONFLICT (thread_id) DO UPDATE
                    SET owner_token = EXCLUDED.owner_token,
                        lease_expires_at = EXCLUDED.lease_expires_at
                    WHERE thread_locks.lease_expires_at <= now()
                    RETURNING owner_token
                    """,
                    (
                        thread_id,
                        owner_token,
                        self._lock_lease_seconds,
                    ),
                ).fetchone()
            if acquired is not None:
                break
            if monotonic() >= deadline:
                raise ThreadBusyError("Conversation is busy with another request.")
            sleep(0.05)

        stop_heartbeat = Event()
        lost_lease = Event()
        heartbeat_errors: list[Exception] = []

        def renew_lease() -> None:
            interval = max(1, self._lock_lease_seconds // 3)
            while not stop_heartbeat.wait(interval):
                try:
                    with self._pool.connection() as connection:
                        result = connection.execute(
                            """
                            UPDATE thread_locks
                            SET lease_expires_at =
                                now() + (%s * interval '1 second')
                            WHERE thread_id = %s AND owner_token = %s
                            """,
                            (
                                self._lock_lease_seconds,
                                thread_id,
                                owner_token,
                            ),
                        )
                        if result.rowcount != 1:
                            lost_lease.set()
                            return
                except Exception as error:
                    heartbeat_errors.append(error)
                    return

        heartbeat = Thread(target=renew_lease, daemon=True)
        heartbeat.start()
        operation_error: BaseException | None = None
        try:
            yield
        except BaseException as error:
            operation_error = error

        stop_heartbeat.set()
        heartbeat.join()
        release_error: Exception | None = None
        try:
            with self._pool.connection() as connection:
                connection.execute(
                    """
                    DELETE FROM thread_locks
                    WHERE thread_id = %s AND owner_token = %s
                    """,
                    (thread_id, owner_token),
                )
        except Exception as error:
            release_error = error

        if operation_error is not None:
            if release_error is not None:
                raise operation_error from release_error
            raise operation_error
        if heartbeat_errors:
            raise RuntimeError("Could not renew the conversation lock.") from (
                heartbeat_errors[0]
            )
        if lost_lease.is_set():
            raise RuntimeError("The conversation lock lease was lost.")
        if release_error is not None:
            raise RuntimeError("Could not release the conversation lock.") from (
                release_error
            )

    def thread_is_active(self, thread_id: str) -> bool:
        with self._pool.connection() as connection:
            row = connection.execute(
                """
                SELECT 1
                FROM thread_locks
                WHERE thread_id = %s AND lease_expires_at > now()
                """,
                (thread_id,),
            ).fetchone()
        return row is not None

    def get_pending_actions(
        self,
        thread_id: str,
    ) -> list[dict[str, Any]] | None:
        with self._pool.connection() as connection:
            row = connection.execute(
                "SELECT actions FROM pending_approvals WHERE thread_id = %s",
                (thread_id,),
            ).fetchone()
        if row is None:
            return None
        actions = _column(row, "actions", 0)
        if not isinstance(actions, list) or any(
            not isinstance(action, dict) for action in actions
        ):
            raise RuntimeError("Stored pending approval actions are invalid.")
        return actions

    def mark_thread_active(self, thread_id: str) -> None:
        with self._pool.connection() as connection:
            connection.execute(
                """
                INSERT INTO pending_approvals (thread_id, actions)
                VALUES (%s, %s)
                ON CONFLICT (thread_id) DO NOTHING
                """,
                (thread_id, Jsonb([])),
            )

    def set_pending_actions(
        self,
        thread_id: str,
        actions: list[dict[str, Any]],
    ) -> None:
        if any(not isinstance(action, dict) for action in actions):
            raise ValueError("Pending approval actions must be objects.")
        safe_actions = redact_value(actions)
        if not isinstance(safe_actions, list) or any(
            not isinstance(action, dict) for action in safe_actions
        ):
            raise RuntimeError("Pending approval actions could not be sanitized.")
        with self._pool.connection() as connection:
            connection.execute(
                """
                INSERT INTO pending_approvals (thread_id, actions)
                VALUES (%s, %s)
                ON CONFLICT (thread_id) DO UPDATE
                SET actions = EXCLUDED.actions, updated_at = now()
                """,
                (thread_id, Jsonb(safe_actions)),
            )

    def list_pending_actions(self) -> list[tuple[str, list[dict[str, Any]]]]:
        with self._pool.connection() as connection:
            rows = connection.execute(
                """
                SELECT thread_id, actions
                FROM pending_approvals
                ORDER BY updated_at, thread_id
                """
            ).fetchall()
        pending: list[tuple[str, list[dict[str, Any]]]] = []
        for row in rows:
            thread_id = str(_column(row, "thread_id", 0))
            actions = _column(row, "actions", 1)
            if not isinstance(actions, list) or any(
                not isinstance(action, dict) for action in actions
            ):
                raise RuntimeError("Stored pending approval actions are invalid.")
            pending.append((thread_id, actions))
        return pending

    def clear_pending_actions(self, thread_id: str) -> None:
        with self._pool.connection() as connection:
            connection.execute(
                "DELETE FROM pending_approvals WHERE thread_id = %s",
                (thread_id,),
            )

    @staticmethod
    def _session_hash(token: str) -> bytes:
        return hashlib.sha256(token.encode("utf-8")).digest()

    def create_staff_session(self, token: str, ttl_seconds: int) -> None:
        if ttl_seconds <= 0:
            raise ValueError("Session lifetime must be positive.")
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)
        with self._pool.connection() as connection:
            connection.execute(
                """
                INSERT INTO staff_sessions (token_hash, expires_at)
                VALUES (%s, %s)
                ON CONFLICT (token_hash) DO UPDATE
                SET expires_at = EXCLUDED.expires_at
                """,
                (self._session_hash(token), expires_at),
            )

    def valid_staff_session(self, token: str) -> bool:
        token_hash = self._session_hash(token)
        with self._pool.connection() as connection:
            row = connection.execute(
                """
                SELECT 1 FROM staff_sessions
                WHERE token_hash = %s AND expires_at > now()
                """,
                (token_hash,),
            ).fetchone()
            if row is None:
                connection.execute(
                    """
                    DELETE FROM staff_sessions
                    WHERE token_hash = %s AND expires_at <= now()
                    """,
                    (token_hash,),
                )
        return row is not None

    def revoke_staff_session(self, token: str) -> None:
        with self._pool.connection() as connection:
            connection.execute(
                "DELETE FROM staff_sessions WHERE token_hash = %s",
                (self._session_hash(token),),
            )


class PostgresEventSink:
    """Write privacy-sanitized events to JSONL and durable PostgreSQL storage."""

    def __init__(self, pool: _Pool, local_path: str | Path) -> None:
        self._pool = pool
        self._local_path = local_path

    def write(
        self,
        event: str,
        level: str = "INFO",
        **fields: Any,
    ) -> dict[str, Any]:
        record = build_event_record(event, level, **fields)
        with self._pool.connection() as connection:
            connection.execute(
                """
                INSERT INTO audit_events (event, level, thread_id, record)
                VALUES (%s, %s, %s, %s::jsonb)
                """,
                (
                    record["event"],
                    record["level"],
                    record.get("thread_id"),
                    json.dumps(record, ensure_ascii=False),
                ),
            )
        append_event_record(self._local_path, record)
        return record

    def summarize(self) -> dict[str, int]:
        with self._pool.connection() as connection:
            rows = connection.execute(
                "SELECT record FROM audit_events ORDER BY event_id"
            ).fetchall()
        records = [_column(row, "record", 0) for row in rows]
        if any(not isinstance(record, Mapping) for record in records):
            raise RuntimeError("Stored audit event records are invalid.")
        return summarize_records(records)


class PostgresStore(Store):
    """PostgreSQL implementation of the existing safe store operations."""

    def __init__(
        self,
        pool: _Pool,
        today: str | None = None,
        event_sink: EventSink | None = None,
    ) -> None:
        self._pool = pool
        self.event_sink = event_sink
        configured_today = today if today is not None else store_today()
        self._today = date.fromisoformat(configured_today)

    def get_order(self, order_id: str) -> Order | None:
        canonical_id = normalize_order_id(order_id)
        if canonical_id is None:
            return None

        with self._pool.connection() as connection:
            order_row = connection.execute(
                """
                SELECT order_id, customer_name, phone, area, note, status,
                       placed_on, delivered_on, delivery_fee, total
                FROM orders
                WHERE order_id = %s
                """,
                (canonical_id,),
            ).fetchone()
            if order_row is None:
                return None
            item_rows = connection.execute(
                """
                SELECT i.sku, p.name, p.category, i.qty, i.price
                FROM order_items AS i
                JOIN products AS p ON p.sku = i.sku
                WHERE i.order_id = %s
                ORDER BY i.source_order
                """,
                (canonical_id,),
            ).fetchall()

        items: list[OrderItem] = [
            {
                "sku": str(_column(row, "sku", 0)),
                "name": str(_column(row, "name", 1)),
                "category": str(_column(row, "category", 2)),
                "qty": int(_column(row, "qty", 3)),
                "price": int(_column(row, "price", 4)),
                "line_total": int(_column(row, "qty", 3))
                * int(_column(row, "price", 4)),
            }
            for row in item_rows
        ]
        return {
            "order_id": canonical_id,
            "customer_name": str(_column(order_row, "customer_name", 1)),
            "phone": _mask_order_phone(str(_column(order_row, "phone", 2))),
            "area": str(_column(order_row, "area", 3)),
            "note": mask_pii(str(_column(order_row, "note", 4) or "")),
            "status": str(_column(order_row, "status", 5)),
            "placed_on": str(_column(order_row, "placed_on", 6)),
            "delivered_on": (
                str(_column(order_row, "delivered_on", 7))
                if _column(order_row, "delivered_on", 7) is not None
                else None
            ),
            "items": items,
            "delivery_fee": int(_column(order_row, "delivery_fee", 8)),
            "total": int(_column(order_row, "total", 9)),
        }

    def find_products(self, query: str) -> list[Product]:
        normalized_query = query.strip().casefold()
        if not normalized_query:
            return []

        with self._pool.connection() as connection:
            rows = connection.execute(
                """
                SELECT sku, name, category, price, in_stock
                FROM products
                ORDER BY source_order
                """
            ).fetchall()

        matches: list[Product] = []
        for row in rows:
            name = str(_column(row, "name", 1))
            sku = str(_column(row, "sku", 0))
            if (
                normalized_query not in name.casefold()
                and normalized_query not in sku.casefold()
            ):
                continue
            matches.append(
                {
                    "sku": sku,
                    "name": name,
                    "category": str(_column(row, "category", 2)),
                    "price": int(_column(row, "price", 3)),
                    "in_stock": bool(_column(row, "in_stock", 4)),
                }
            )
            if len(matches) == 5:
                break
        return matches

    def _refund_context(
        self,
        connection: Any,
        order_id: str,
        sku: str,
        reason: str,
        *,
        lock_order: bool = False,
    ) -> tuple[RefundCheck, _CatalogRefundContext | None]:
        canonical_id = normalize_order_id(order_id)
        if canonical_id is None:
            return (
                {"eligible": False, "amount": 0, "message": "Invalid order ID."},
                None,
            )

        lock_clause = " FOR UPDATE" if lock_order else ""
        order_row = connection.execute(
            """
            SELECT status, delivered_on
            FROM orders
            WHERE order_id = %s
            """ + lock_clause,
            (canonical_id,),
        ).fetchone()
        if order_row is None:
            return (
                {"eligible": False, "amount": 0, "message": "Order not found."},
                None,
            )
        if str(_column(order_row, "status", 0)) != "delivered":
            return (
                {
                    "eligible": False,
                    "amount": 0,
                    "message": "Order has not been delivered.",
                },
                None,
            )

        normalized_sku = sku.strip().casefold()
        item_row = connection.execute(
            """
            SELECT i.sku, i.qty, i.price, p.category
            FROM order_items AS i
            JOIN products AS p ON p.sku = i.sku
            WHERE i.order_id = %s AND lower(i.sku) = lower(%s)
            """,
            (canonical_id, normalized_sku),
        ).fetchone()
        if item_row is None:
            return (
                {
                    "eligible": False,
                    "amount": 0,
                    "message": "Item not found in order.",
                },
                None,
            )

        normalized_reason = _normalize_reason(reason)
        if normalized_reason not in _SUPPORTED_REASONS:
            return (
                {
                    "eligible": False,
                    "amount": 0,
                    "message": "Unsupported refund reason.",
                },
                None,
            )

        category = str(_column(item_row, "category", 3)).casefold()
        if not _reason_allowed_for_category(category, normalized_reason):
            return (
                {
                    "eligible": False,
                    "amount": 0,
                    "message": "Reason is not allowed for this product category.",
                },
                None,
            )

        delivered_on_value = _column(order_row, "delivered_on", 1)
        if delivered_on_value is None:
            return (
                {
                    "eligible": False,
                    "amount": 0,
                    "message": "Order has no delivery date.",
                },
                None,
            )
        delivered_on = date.fromisoformat(str(delivered_on_value))
        allowed_days = 1 if category == "fresh" else 7
        if (self._today - delivered_on).days > allowed_days:
            return (
                {
                    "eligible": False,
                    "amount": 0,
                    "message": "Refund window has expired.",
                },
                None,
            )

        actual_sku = str(_column(item_row, "sku", 0))
        refund_row = connection.execute(
            """
            SELECT 1
            FROM refunds
            WHERE order_id = %s AND lower(sku) = lower(%s)
            """,
            (canonical_id, actual_sku),
        ).fetchone()
        if refund_row is not None:
            return (
                {
                    "eligible": False,
                    "amount": 0,
                    "message": "This item line has already been refunded.",
                },
                None,
            )

        quantity = int(_column(item_row, "qty", 1))
        price = int(_column(item_row, "price", 2))
        context: _CatalogRefundContext = {
            "order_id": canonical_id,
            "status": str(_column(order_row, "status", 0)),
            "delivered_on": str(delivered_on),
            "sku": actual_sku,
            "qty": quantity,
            "price": price,
            "category": category,
        }
        return (
            {
                "eligible": True,
                "amount": quantity * price,
                "message": "Refund eligible.",
            },
            context,
        )

    def check_refund(
        self,
        order_id: str,
        sku: str,
        reason: str,
    ) -> RefundCheck:
        with self._pool.connection() as connection:
            result, _ = self._refund_context(
                connection,
                order_id,
                sku,
                reason,
            )
        return result

    def issue_refund(
        self,
        order_id: str,
        sku: str,
        reason: str,
    ) -> RefundSuccess | OperationFailure:
        with self._pool.connection() as connection:
            with connection.transaction():
                eligibility, context = self._refund_context(
                    connection,
                    order_id,
                    sku,
                    reason,
                    lock_order=True,
                )
                if not eligibility["eligible"] or context is None:
                    return {"ok": False, "error": eligibility["message"]}

                counter_row = connection.execute(
                    """
                    UPDATE id_counters
                    SET value = value + 1
                    WHERE name = 'refund'
                    RETURNING value
                    """
                ).fetchone()
                if counter_row is None:
                    raise RuntimeError("The refund identifier counter is missing.")
                refund_number = int(_column(counter_row, "value", 0))
                refund_id = f"RF-{refund_number:04d}"
                normalized_reason = _normalize_reason(reason)
                connection.execute(
                    """
                    INSERT INTO refunds
                        (refund_number, refund_id, order_id, sku, reason, amount)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        refund_number,
                        refund_id,
                        context["order_id"],
                        context["sku"],
                        normalized_reason,
                        eligibility["amount"],
                    ),
                )
        return {
            "ok": True,
            "refund_id": refund_id,
            "amount": eligibility["amount"],
        }

    def create_ticket(
        self,
        summary: str,
        category: str,
        priority: str,
        order_id: str | None = None,
    ) -> TicketSuccess | OperationFailure:
        if not 1 <= len(summary) <= 200:
            return {
                "ok": False,
                "error": "Ticket summary must contain 1 to 200 characters.",
            }
        if category not in _TICKET_CATEGORIES:
            return {"ok": False, "error": "Unsupported ticket category."}
        if priority not in _TICKET_PRIORITIES:
            return {"ok": False, "error": "Unsupported ticket priority."}

        canonical_id: str | None = None
        with self._pool.connection() as connection:
            with connection.transaction():
                if order_id is not None:
                    canonical_id = normalize_order_id(order_id)
                    if canonical_id is None:
                        return {
                            "ok": False,
                            "error": "Ticket order ID is invalid or unknown.",
                        }
                    order_row = connection.execute(
                        "SELECT 1 FROM orders WHERE order_id = %s",
                        (canonical_id,),
                    ).fetchone()
                    if order_row is None:
                        return {
                            "ok": False,
                            "error": "Ticket order ID is invalid or unknown.",
                        }

                counter_row = connection.execute(
                    """
                    UPDATE id_counters
                    SET value = value + 1
                    WHERE name = 'ticket'
                    RETURNING value
                    """
                ).fetchone()
                if counter_row is None:
                    raise RuntimeError("The ticket identifier counter is missing.")
                ticket_number = int(_column(counter_row, "value", 0))
                ticket_id = f"T-{ticket_number:04d}"
                connection.execute(
                    """
                    INSERT INTO tickets
                        (ticket_number, ticket_id, summary, category, priority, order_id)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        ticket_number,
                        ticket_id,
                        summary,
                        category,
                        priority,
                        canonical_id,
                    ),
                )
        return {"ok": True, "ticket_id": ticket_id}

    def list_tickets(self) -> list[Ticket]:
        with self._pool.connection() as connection:
            rows = connection.execute(
                """
                SELECT ticket_id, summary, category, priority, order_id
                FROM tickets
                ORDER BY ticket_number
                """
            ).fetchall()
        return [
            {
                "ticket_id": str(_column(row, "ticket_id", 0)),
                "summary": str(_column(row, "summary", 1)),
                "category": str(_column(row, "category", 2)),
                "priority": str(_column(row, "priority", 3)),
                "order_id": (
                    str(_column(row, "order_id", 4))
                    if _column(row, "order_id", 4) is not None
                    else None
                ),
            }
            for row in rows
        ]

    def list_refunds(self) -> list[Refund]:
        with self._pool.connection() as connection:
            rows = connection.execute(
                """
                SELECT refund_id, order_id, sku, reason, amount
                FROM refunds
                ORDER BY refund_number
                """
            ).fetchall()
        return [
            {
                "refund_id": str(_column(row, "refund_id", 0)),
                "order_id": str(_column(row, "order_id", 1)),
                "sku": str(_column(row, "sku", 2)),
                "reason": str(_column(row, "reason", 3)),
                "amount": int(_column(row, "amount", 4)),
            }
            for row in rows
        ]
