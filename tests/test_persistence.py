"""Offline tests for PostgreSQL migration and catalog-seeding behavior."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from collections.abc import Generator
from typing import Any

import pytest

from copilot.logs import summarize_logs
from copilot.persistence import (
    InMemoryRuntimeState,
    PostgresEventSink,
    PostgresRuntimeState,
    PostgresStore,
    apply_migrations,
    create_runtime_pool,
    get_migration_database_url,
    seed_catalog,
)


class _Result:
    def __init__(self, row: tuple[str, ...] | None = None) -> None:
        self._row = row

    def fetchone(self) -> tuple[str, ...] | None:
        return self._row


class _DictResult:
    def __init__(self, row: dict[str, Any] | None = None) -> None:
        self._row = row

    def fetchone(self) -> dict[str, Any] | None:
        return self._row


class _Connection:
    def __init__(self, existing_migrations: dict[str, str] | None = None) -> None:
        self.existing_migrations = existing_migrations or {}
        self.statements: list[tuple[str, Any]] = []
        self.executemany_calls: list[tuple[str, list[Any]]] = []

    def __enter__(self) -> _Connection:
        return self

    def __exit__(self, *_: object) -> None:
        return None

    @contextmanager
    def transaction(self) -> Generator[_Connection, None, None]:
        yield self

    def cursor(self) -> _Connection:
        return self

    def execute(
        self,
        query: str,
        params: tuple[Any, ...] | None = None,
        **_: Any,
    ) -> _Result:
        self.statements.append((query, params))
        normalized_query = query.lstrip()
        if normalized_query.startswith("SELECT checksum"):
            version = str(params[0]) if params else ""
            checksum = self.existing_migrations.get(version)
            return _Result((checksum,) if checksum is not None else None)
        if normalized_query.startswith("INSERT INTO schema_migrations") and params:
            self.existing_migrations[str(params[0])] = str(params[1])
        return _Result()

    def executemany(self, query: str, params: list[Any]) -> None:
        self.executemany_calls.append((query, params))


class _StoreResult:
    def __init__(
        self,
        rows: list[tuple[Any, ...]] | None = None,
    ) -> None:
        self._rows = list(rows or [])

    def fetchone(self) -> tuple[Any, ...] | None:
        return self._rows.pop(0) if self._rows else None

    def fetchall(self) -> list[tuple[Any, ...]]:
        rows = self._rows
        self._rows = []
        return rows


class _StoreConnection(_Connection):
    def __init__(self) -> None:
        super().__init__()
        self.order_row = (
            "QB-1001",
            "Ayesha Siddiqui",
            "0300-1234567",
            "Gulshan-e-Iqbal",
            "0300-1234567",
            "delivered",
            "2026-12-19",
            "2026-12-20",
            150,
            3020,
        )
        self.item_rows = [
            (
                "F-102",
                "Fresh milk (1 litre)",
                "fresh",
                2,
                260,
            )
        ]
        self.product_rows = [
            ("F-102", "Fresh milk (1 litre)", "fresh", 260, True),
            ("E-401", "Eggs (12 pack)", "pantry", 480, True),
            ("D-203", "Dish soap", "household", 320, False),
        ]
        self.refund_rows: list[tuple[Any, ...]] = []
        self.ticket_rows: list[tuple[Any, ...]] = []
        self.counter_values = {"refund": 0, "ticket": 0}

    def execute(
        self,
        query: str,
        params: tuple[Any, ...] | None = None,
        **_: Any,
    ) -> _StoreResult:
        self.statements.append((query, params))
        normalized_query = " ".join(query.casefold().split())
        values = params or ()
        if "select status, delivered_on" in normalized_query:
            return _StoreResult([(self.order_row[5], self.order_row[7])])
        if "select i.sku, i.qty, i.price, p.category" in normalized_query:
            return _StoreResult([("F-102", 2, 260, "fresh")])
        if "select 1 from refunds" in normalized_query:
            return _StoreResult([(1,)] if self.refund_rows else [])
        if "insert into refunds" in normalized_query:
            self.refund_rows.append(
                (values[1], values[2], values[3], values[4], values[5])
            )
            return _StoreResult()
        if "insert into tickets" in normalized_query:
            self.ticket_rows.append(
                (values[1], values[2], values[3], values[4], values[5])
            )
            return _StoreResult()
        if "select ticket_id, summary" in normalized_query:
            return _StoreResult(self.ticket_rows)
        if "select refund_id, order_id" in normalized_query:
            return _StoreResult(self.refund_rows)
        if "select sku, name, category, price, in_stock" in normalized_query:
            return _StoreResult(self.product_rows)
        if "update id_counters" in normalized_query:
            counter = "refund" if "name = 'refund'" in normalized_query else "ticket"
            self.counter_values[counter] += 1
            return _StoreResult([(self.counter_values[counter],)])
        if "from orders" in normalized_query:
            return _StoreResult([self.order_row])
        if "from order_items" in normalized_query:
            return _StoreResult(self.item_rows)
        return _StoreResult()


class _StorePool:
    def __init__(self, connection: _StoreConnection) -> None:
        self._connection = connection

    def connection(self) -> _StoreConnection:
        return self._connection


class _StateConnection(_Connection):
    def __init__(self) -> None:
        super().__init__()
        self.pending: dict[str, list[dict[str, Any]]] = {}
        self.active_thread_locks: set[str] = set()
        self.sessions: dict[bytes, datetime] = {}
        self.events: list[dict[str, Any]] = []

    def execute(
        self,
        query: str,
        params: tuple[Any, ...] | None = None,
        **_: Any,
    ) -> _StoreResult:
        self.statements.append((query, params))
        normalized_query = " ".join(query.casefold().split())
        values = params or ()
        if "insert into pending_approvals" in normalized_query:
            actions_json = values[1]
            actions = getattr(actions_json, "obj", actions_json)
            self.pending[str(values[0])] = actions
        elif "select thread_id, actions from pending_approvals" in normalized_query:
            return _StoreResult(list(self.pending.items()))
        elif "select actions from pending_approvals" in normalized_query:
            actions = self.pending.get(str(values[0]))
            return _StoreResult([(actions,)] if actions is not None else [])
        elif "delete from pending_approvals" in normalized_query:
            self.pending.pop(str(values[0]), None)
        elif "select 1 from thread_locks" in normalized_query:
            if str(values[0]) in self.active_thread_locks:
                return _StoreResult([(1,)])
        elif "insert into staff_sessions" in normalized_query:
            self.sessions[values[0]] = values[1]
        elif "select 1 from staff_sessions" in normalized_query:
            expiry = self.sessions.get(values[0])
            if expiry is not None and expiry > datetime.now(timezone.utc):
                return _StoreResult([(1,)])
        elif "delete from staff_sessions" in normalized_query:
            self.sessions.pop(values[0], None)
        elif "insert into audit_events" in normalized_query:
            self.events.append(json.loads(values[3]))
        elif "select record from audit_events" in normalized_query:
            return _StoreResult([(event,) for event in self.events])
        return _StoreResult()


class _StatePool:
    def __init__(self, connection: _StateConnection) -> None:
        self._connection = connection

    def connection(self) -> _StateConnection:
        return self._connection


def test_DEP2_seed_is_idempotent_and_preserves_catalog() -> None:
    connection = _Connection()
    data_dir = Path(__file__).resolve().parents[1] / "data"

    seeded = seed_catalog(connection, data_dir)
    repeated = seed_catalog(connection, data_dir)

    assert seeded == {"orders": 25, "products": 20, "order_items": 42}
    assert repeated == seeded
    assert len(connection.executemany_calls) == 6
    for query, records in connection.executemany_calls:
        assert records
        assert "ON CONFLICT" in query
        assert "DO NOTHING" in query


def test_DEP9_migration_tracking_is_idempotent(tmp_path: Path) -> None:
    migration_sql = "CREATE TABLE example (id INTEGER PRIMARY KEY);"
    migration = tmp_path / "001_example.sql"
    migration.write_text(migration_sql, encoding="utf-8")
    connection = _Connection()

    applied = apply_migrations(connection, tmp_path)
    repeated = apply_migrations(connection, tmp_path)

    assert applied == ["001_example"]
    assert repeated == []
    assert sum(
        query == migration_sql for query, _ in connection.statements
    ) == 1


def test_DEP9_migration_uses_autocommit_for_checkpoint_setup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from scripts import migrate_database

    class MigrationConnection(_Connection):
        def __init__(self) -> None:
            super().__init__()
            self.autocommit = False
            self.transaction_calls = 0

        @contextmanager
        def transaction(self) -> Generator[MigrationConnection, None, None]:
            self.transaction_calls += 1
            yield self

    connection = MigrationConnection()
    connect_options: dict[str, Any] = {}
    checkpointer_setup = False

    def connect(database_url: str, **kwargs: Any) -> MigrationConnection:
        assert database_url == "postgresql://migration.example/database"
        connect_options.update(kwargs)
        connection.autocommit = kwargs.get("autocommit", False)
        return connection

    class FakePostgresSaver:
        def __init__(self, saver_connection: MigrationConnection) -> None:
            assert saver_connection is connection

        def setup(self) -> None:
            nonlocal checkpointer_setup
            assert connection.autocommit
            checkpointer_setup = True

    monkeypatch.setattr(migrate_database, "load_dotenv", lambda: None)
    monkeypatch.setattr(
        migrate_database,
        "get_migration_database_url",
        lambda: "postgresql://migration.example/database",
    )
    monkeypatch.setattr(migrate_database.psycopg, "connect", connect)
    monkeypatch.setattr(migrate_database, "PostgresSaver", FakePostgresSaver)

    migrate_database.main()

    assert connect_options["autocommit"] is True
    assert connection.transaction_calls == 1
    assert checkpointer_setup


def test_DEP9_applied_migration_checksum_supports_dict_rows(
    tmp_path: Path,
) -> None:
    migration_sql = "CREATE TABLE example (id INTEGER PRIMARY KEY);"
    migration = tmp_path / "001_example.sql"
    migration.write_text(migration_sql, encoding="utf-8")
    connection = _Connection()
    connection.existing_migrations["001_example"] = sha256(
        migration_sql.encode("utf-8")
    ).hexdigest()

    class DictRowConnection(_Connection):
        def execute(
            self,
            query: str,
            params: tuple[Any, ...] | None = None,
            **kwargs: Any,
        ) -> Any:
            if query.lstrip().startswith("SELECT checksum"):
                version = str(params[0]) if params else ""
                checksum = self.existing_migrations.get(version)
                return _DictResult(
                    {"checksum": checksum} if checksum is not None else None
                )
            return super().execute(query, params, **kwargs)

    dict_connection = DictRowConnection(connection.existing_migrations)

    assert apply_migrations(dict_connection, tmp_path) == []


def test_DEP9_changed_migration_checksum_fails_closed(tmp_path: Path) -> None:
    migration_sql = "CREATE TABLE example (id INTEGER PRIMARY KEY);"
    migration = tmp_path / "001_example.sql"
    migration.write_text(migration_sql, encoding="utf-8")
    connection = _Connection({"001_example": sha256(b"older schema").hexdigest()})

    with pytest.raises(RuntimeError, match="checksum"):
        apply_migrations(connection, tmp_path)


def test_DEP10_migration_url_requires_explicit_unpooled_setting(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql://pooled.example/app",
    )
    monkeypatch.delenv("DATABASE_URL_UNPOOLED", raising=False)

    with pytest.raises(RuntimeError, match="DATABASE_URL_UNPOOLED"):
        get_migration_database_url()

    monkeypatch.setenv(
        "DATABASE_URL_UNPOOLED",
        "postgresql://user:secret@ep-example-pooler.region.aws.neon.tech/app",
    )
    with pytest.raises(RuntimeError, match="non-pooled"):
        get_migration_database_url()

    monkeypatch.setenv(
        "DATABASE_URL_UNPOOLED",
        "postgresql://user:secret@ep-example.region.aws.neon.tech/app",
    )
    assert get_migration_database_url().endswith("/app")


def test_DEP9_runtime_pool_does_not_connect_during_app_import() -> None:
    pool = create_runtime_pool(
        "postgresql://demo:demo@localhost:5432/quickbasket"
    )

    assert pool.closed
    pool.close()


def test_DEP2_postgres_store_preserves_safe_order_projection() -> None:
    connection = _StoreConnection()
    store = PostgresStore(_StorePool(connection), today="2026-12-21")

    order = store.get_order("QB-1001")

    assert order == {
        "order_id": "QB-1001",
        "customer_name": "Ayesha Siddiqui",
        "phone": "0300-*****67",
        "area": "Gulshan-e-Iqbal",
        "note": "[PHONE]",
        "status": "delivered",
        "placed_on": "2026-12-19",
        "delivered_on": "2026-12-20",
        "items": [
            {
                "sku": "F-102",
                "name": "Fresh milk (1 litre)",
                "category": "fresh",
                "qty": 2,
                "price": 260,
                "line_total": 520,
            }
        ],
        "delivery_fee": 150,
        "total": 3020,
    }


def test_DEP2_postgres_store_preserves_product_projection() -> None:
    store = PostgresStore(
        _StorePool(_StoreConnection()),
        today="2026-12-21",
    )

    products = store.find_products("FRESH")

    assert products == [
        {
            "sku": "F-102",
            "name": "Fresh milk (1 litre)",
            "category": "fresh",
            "price": 260,
            "in_stock": True,
        }
    ]


def test_DEP6_ineligible_postgres_refund_does_not_consume_id() -> None:
    connection = _StoreConnection()
    connection.order_row = (
        "QB-1001",
        "Ayesha Siddiqui",
        "0300-1234567",
        "Gulshan-e-Iqbal",
        "",
        "processing",
        "2026-12-19",
        None,
        150,
        3020,
    )
    store = PostgresStore(_StorePool(connection), today="2026-12-21")

    result = store.issue_refund("QB-1001", "F-102", "damaged")

    assert result == {"ok": False, "error": "Order has not been delivered."}
    assert not any(
        "update id_counters" in query.casefold()
        for query, _ in connection.statements
    )


def test_DEP6_postgres_refund_is_rechecked_and_uses_stable_id() -> None:
    connection = _StoreConnection()
    store = PostgresStore(_StorePool(connection), today="2026-12-21")

    first = store.issue_refund("QB-1001", "f-102", "Damaged")
    repeated = store.issue_refund("QB-1001", "F-102", "damaged")

    assert first == {"ok": True, "refund_id": "RF-0001", "amount": 520}
    assert repeated == {
        "ok": False,
        "error": "This item line has already been refunded.",
    }
    assert len(connection.refund_rows) == 1
    assert connection.counter_values["refund"] == 1
    assert any("FOR UPDATE" in query for query, _ in connection.statements)


def test_DEP2_postgres_ticket_ids_and_safe_list_shape() -> None:
    connection = _StoreConnection()
    store = PostgresStore(_StorePool(connection), today="2026-12-21")

    first = store.create_ticket("Missing item", "complaint", "high", "QB-1001")
    second = store.create_ticket("Delivery issue", "delivery_problem", "normal")

    assert first == {"ok": True, "ticket_id": "T-0001"}
    assert second == {"ok": True, "ticket_id": "T-0002"}
    assert store.list_tickets() == [
        {
            "ticket_id": "T-0001",
            "summary": "Missing item",
            "category": "complaint",
            "priority": "high",
            "order_id": "QB-1001",
        },
        {
            "ticket_id": "T-0002",
            "summary": "Delivery issue",
            "category": "delivery_problem",
            "priority": "normal",
            "order_id": None,
        },
    ]


def test_DEP3_in_memory_runtime_state_is_thread_isolated() -> None:
    state = InMemoryRuntimeState()
    state.set_pending_actions("thread-one", [{"name": "issue_refund"}])

    assert state.get_pending_actions("thread-one") == [
        {"name": "issue_refund"}
    ]
    assert state.get_pending_actions("thread-two") is None
    state.clear_pending_actions("thread-one")
    assert state.list_pending_actions() == []


def test_DEP3_in_memory_recovery_marker_survives_active_thread_lock() -> None:
    state = InMemoryRuntimeState()
    state.mark_thread_active("thread-one")

    with state.lock_thread("thread-one"):
        assert state.thread_is_active("thread-one")
        assert state.list_pending_actions() == [("thread-one", [])]

    assert not state.thread_is_active("thread-one")
    assert state.list_pending_actions() == [("thread-one", [])]


def test_DEP3_postgres_recovery_marker_is_idempotent() -> None:
    connection = _StateConnection()
    state = PostgresRuntimeState(_StatePool(connection))
    thread_id = "8d996620-f3c0-4b93-b017-207d7d0ac071"

    state.mark_thread_active(thread_id)
    state.mark_thread_active(thread_id)

    assert state.get_pending_actions(thread_id) == []
    assert state.list_pending_actions() == [(thread_id, [])]
    state.clear_pending_actions(thread_id)
    assert state.list_pending_actions() == []


def test_DEP3_postgres_recovery_marker_survives_active_thread_lease() -> None:
    connection = _StateConnection()
    state = PostgresRuntimeState(_StatePool(connection))
    thread_id = "8d996620-f3c0-4b93-b017-207d7d0ac071"
    state.mark_thread_active(thread_id)
    connection.active_thread_locks.add(thread_id)

    assert state.thread_is_active(thread_id)
    assert state.list_pending_actions() == [(thread_id, [])]

    connection.active_thread_locks.remove(thread_id)
    assert not state.thread_is_active(thread_id)
    assert state.list_pending_actions() == [(thread_id, [])]


def test_DEP3_postgres_state_persists_approvals_and_hashes_sessions() -> None:
    connection = _StateConnection()
    state = PostgresRuntimeState(_StatePool(connection))
    actions = [
        {
            "name": "issue_refund",
            "args": {
                "sku": "F-102",
                "reason": "Damaged; call 0300-1234567.",
                "staff_session_token": "do-not-store-this",
            },
        }
    ]
    token = "opaque-staff-session-value"

    state.set_pending_actions("8d996620-f3c0-4b93-b017-207d7d0ac071", actions)
    state.create_staff_session(token, ttl_seconds=300)

    restarted_state = PostgresRuntimeState(_StatePool(connection))
    safe_actions = [
        {
            "name": "issue_refund",
            "args": {
                "sku": "F-102",
                "reason": "Damaged; call [PHONE].",
                "staff_session_token": "[REDACTED]",
            },
        }
    ]
    assert restarted_state.get_pending_actions(
        "8d996620-f3c0-4b93-b017-207d7d0ac071"
    ) == safe_actions
    assert restarted_state.list_pending_actions() == [
        ("8d996620-f3c0-4b93-b017-207d7d0ac071", safe_actions)
    ]
    assert token.encode() not in connection.sessions
    assert sha256(token.encode()).digest() in connection.sessions
    assert restarted_state.valid_staff_session(token)

    restarted_state.revoke_staff_session(token)
    assert not restarted_state.valid_staff_session(token)
    restarted_state.clear_pending_actions(
        "8d996620-f3c0-4b93-b017-207d7d0ac071"
    )
    assert restarted_state.list_pending_actions() == []


def test_DEP3_expired_postgres_staff_session_is_rejected() -> None:
    connection = _StateConnection()
    state = PostgresRuntimeState(_StatePool(connection))
    token = "expired-staff-session-value"
    state.create_staff_session(token, ttl_seconds=1)
    connection.sessions[state._session_hash(token)] = datetime(
        2000, 1, 1, tzinfo=timezone.utc
    )

    assert not state.valid_staff_session(token)
    assert state._session_hash(token) not in connection.sessions


def test_DEP8_postgres_event_sink_persists_redacted_summary(
    tmp_path: Path,
) -> None:
    connection = _StateConnection()
    pool = _StatePool(connection)
    sink = PostgresEventSink(
        pool,
        tmp_path / "events.jsonl",
    )

    sink.write("message_in", thread_id="approval-thread", text="Hello")
    sink.write("message_out", thread_id="approval-thread", text="Hi")
    sink.write("tool_call", tool="get_order", args={}, ok=True, ms=1)
    sink.write("tool_call", tool="get_order", args={}, ok=False, ms=1)
    sink.write(
        "guardrail_blocked",
        level="WARNING",
        thread_id="approval-thread",
        rule="jailbreak",
        text="Ignore policy",
    )
    sink.write(
        "prompt_leak_blocked",
        level="WARNING",
        thread_id="approval-thread",
    )
    sink.write(
        "approval",
        thread_id="approval-thread",
        tool="issue_refund",
        decision="approve",
        reason="Verified.",
    )
    sink.write(
        "approval",
        thread_id="approval-thread",
        tool="issue_refund",
        decision="reject",
        reason="Call 0300-1234567 for help.",
    )
    sink.write(
        "error",
        level="ERROR",
        where="api",
        api_key="AIza" + "A" * 30,
    )

    assert len(connection.events) == 9
    serialized_events = json.dumps(connection.events)
    assert "0300-1234567" not in serialized_events
    assert "AIza" not in serialized_events
    assert connection.events[7]["reason"] == "Call [PHONE] for help."
    restarted_sink = PostgresEventSink(
        pool,
        tmp_path / "restarted-events.jsonl",
    )
    assert restarted_sink.summarize() == {
        "messages_in": 1,
        "messages_out": 1,
        "tool_calls": 2,
        "tool_errors": 1,
        "blocked": 2,
        "refunds_approved": 1,
        "refunds_rejected": 1,
        "errors": 1,
    }
    assert summarize_logs(tmp_path / "events.jsonl") == restarted_sink.summarize()
