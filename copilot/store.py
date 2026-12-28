"""Deterministic order, product, refund, and ticket operations."""

from __future__ import annotations

import json
import sqlite3
from threading import RLock
from functools import wraps
import re
from datetime import date
from pathlib import Path
from typing import Any, Literal, TypedDict

from copilot.config import store_today
from copilot.safety import mask_pii

_SUPPORTED_REASONS = frozenset(
    {
        "damaged",
        "wrong_item",
        "missing",
        "expired",
        "not_working",
        "changed_mind",
    }
)
_TICKET_CATEGORIES = frozenset(
    {
        "order_status",
        "refund",
        "delivery_problem",
        "product_question",
        "complaint",
        "other",
    }
)
_TICKET_PRIORITIES = frozenset({"low", "normal", "high", "urgent"})
_ORDER_ID_PATTERN = re.compile(r"(?i)(?:#)?\s*QB(?:-|\s+)?(\d{4})")


class OrderItem(TypedDict):
    sku: str
    name: str
    category: str
    qty: int
    price: int
    line_total: int


class Order(TypedDict):
    order_id: str
    customer_name: str
    phone: str
    area: str
    note: str
    status: str
    placed_on: str
    delivered_on: str | None
    items: list[OrderItem]
    delivery_fee: int
    total: int


class Product(TypedDict):
    sku: str
    name: str
    category: str
    price: int
    in_stock: bool


class RefundCheck(TypedDict):
    eligible: bool
    amount: int
    message: str


class Refund(TypedDict):
    refund_id: str
    order_id: str
    sku: str
    reason: str
    amount: int


class Ticket(TypedDict):
    ticket_id: str
    summary: str
    category: str
    priority: str
    order_id: str | None


class RefundSuccess(TypedDict):
    ok: Literal[True]
    refund_id: str
    amount: int


class TicketSuccess(TypedDict):
    ok: Literal[True]
    ticket_id: str


class OperationFailure(TypedDict):
    ok: Literal[False]
    error: str


def _read_records(path: Path) -> list[dict[str, Any]]:
    records: Any = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(records, list) or any(
        not isinstance(record, dict) for record in records
    ):
        raise ValueError(f"{path} must contain a JSON array of objects.")
    return records


def _normalize_reason(reason: str) -> str:
    return re.sub(r"[\s-]+", "_", reason.strip().casefold())


def _reason_allowed_for_category(category: str, reason: str) -> bool:
    if reason in {"damaged", "wrong_item", "missing"}:
        return category in {"fresh", "grocery", "household", "electronics"}
    if reason == "expired":
        return category in {"fresh", "grocery"}
    if reason == "not_working":
        return category == "electronics"
    if reason == "changed_mind":
        return category in {"grocery", "household"}
    return False


def _mask_order_phone(phone: str) -> str:
    digits = "".join(character for character in phone if character.isdigit())
    if len(digits) <= 6:
        return "[PHONE]"
    return f"{digits[:4]}-{'*' * (len(digits) - 6)}{digits[-2:]}"


def normalize_order_id(text: str) -> str | None:
    """Return a canonical QuickBasket order ID, or None for invalid input."""
    match = _ORDER_ID_PATTERN.fullmatch(text.strip())
    if match is None:
        return None
    return f"QB-{match.group(1)}"


def _persistent(operation: Any) -> Any:
    @wraps(operation)
    def run(self: Store, *args: Any, **kwargs: Any) -> Any:
        with self._lock:
            if self._db is None or self._db.in_transaction:
                return operation(self, *args, **kwargs)
            with self._db as db:
                db.execute("BEGIN IMMEDIATE")
                self._refresh()
                result = operation(self, *args, **kwargs)
                if isinstance(result, dict) and result.get("ok"):
                    db.execute(
                        "INSERT OR REPLACE INTO store_state VALUES (1,?,?)",
                        (json.dumps(self._tickets), json.dumps(self._refunds)),
                    )
                return result

    return run


class Store:
    """Load supplied catalog data and keep refund/ticket state per instance."""

    def __init__(
        self,
        data_dir: str | Path = "data",
        today: str | None = None,
        db_path: str | Path | None = None,
    ) -> None:
        root = Path(data_dir)
        order_records = _read_records(root / "orders.json")
        self._products = _read_records(root / "products.json")
        self._orders = {
            str(order["order_id"]).upper(): order for order in order_records
        }
        self._products_by_sku = {
            str(product["sku"]).casefold(): product for product in self._products
        }
        configured_today = today if today is not None else store_today()
        self._today = date.fromisoformat(configured_today)
        self._refunds: list[Refund] = []
        self._tickets: list[Ticket] = []
        self._next_refund_number = 1
        self._next_ticket_number = 1

        self._lock = RLock()
        self._db = None
        if db_path is not None:
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
            self._db = sqlite3.connect(db_path, check_same_thread=False)
            self._db.execute(
                "CREATE TABLE IF NOT EXISTS store_state(id INTEGER PRIMARY KEY,tickets TEXT,refunds TEXT)"
            )
            self._refresh()

    def _refresh(self) -> None:
        row = self._db.execute(
            "SELECT tickets,refunds FROM store_state WHERE id=1"
        ).fetchone()
        if row:
            self._tickets,self._refunds=map(json.loads,row)
            self._next_ticket_number=len(self._tickets)+1
            self._next_refund_number=len(self._refunds)+1

    def _find_order_item(
        self, order: dict[str, Any], sku: str
    ) -> dict[str, Any] | None:
        for item in order["items"]:
            if str(item["sku"]).casefold() == sku.casefold():
                return item
        return None

    def get_order(self, order_id: str) -> Order | None:
        """Return the privacy-safe public projection for a known order."""
        canonical_id = normalize_order_id(order_id)
        if canonical_id is None:
            return None
        order = self._orders.get(canonical_id)
        if order is None:
            return None

        items: list[OrderItem] = []
        for item in order["items"]:
            sku = str(item["sku"])
            product = self._products_by_sku.get(sku.casefold())
            if product is None:
                raise ValueError(
                    f"Order {canonical_id} references unknown product SKU {sku}."
                )
            quantity = int(item["qty"])
            price = int(item["price"])
            items.append(
                {
                    "sku": sku,
                    "name": str(product["name"]),
                    "category": str(product["category"]),
                    "qty": quantity,
                    "price": price,
                    "line_total": quantity * price,
                }
            )

        return {
            "order_id": canonical_id,
            "customer_name": str(order["customer_name"]),
            "phone": _mask_order_phone(str(order["phone"])),
            "area": str(order["area"]),
            "note": mask_pii(str(order.get("note") or "")),
            "status": str(order["status"]),
            "placed_on": str(order["placed_on"]),
            "delivered_on": (
                str(order["delivered_on"])
                if order["delivered_on"] is not None
                else None
            ),
            "items": items,
            "delivery_fee": int(order["delivery_fee"]),
            "total": int(order["total"]),
        }

    def find_products(self, query: str) -> list[Product]:
        """Find up to five catalog products by case-insensitive name or SKU."""
        normalized_query = query.strip().casefold()
        if not normalized_query:
            return []

        matches: list[Product] = []
        for product in self._products:
            name = str(product["name"])
            sku = str(product["sku"])
            if (
                normalized_query not in name.casefold()
                and normalized_query not in sku.casefold()
            ):
                continue
            matches.append(
                {
                    "sku": sku,
                    "name": name,
                    "category": str(product["category"]),
                    "price": int(product["price"]),
                    "in_stock": bool(product["in_stock"]),
                }
            )
            if len(matches) == 5:
                break
        return matches

    @_persistent
    def check_refund(self, order_id: str, sku: str, reason: str) -> RefundCheck:
        """Check all refund rules and return the amount only if eligible."""
        canonical_id = normalize_order_id(order_id)
        if canonical_id is None:
            return {"eligible": False, "amount": 0, "message": "Invalid order ID."}
        order = self._orders.get(canonical_id)
        if order is None:
            return {"eligible": False, "amount": 0, "message": "Order not found."}
        if order["status"] != "delivered":
            return {
                "eligible": False,
                "amount": 0,
                "message": "Order has not been delivered.",
            }

        normalized_sku = sku.strip().casefold()
        item = self._find_order_item(order, normalized_sku)
        if item is None:
            return {
                "eligible": False,
                "amount": 0,
                "message": "Item not found in order.",
            }

        normalized_reason = _normalize_reason(reason)
        if normalized_reason not in _SUPPORTED_REASONS:
            return {
                "eligible": False,
                "amount": 0,
                "message": "Unsupported refund reason.",
            }

        product = self._products_by_sku.get(normalized_sku)
        if product is None:
            raise ValueError(f"Order {canonical_id} references unknown SKU {sku}.")
        category = str(product["category"]).casefold()
        if not _reason_allowed_for_category(category, normalized_reason):
            return {
                "eligible": False,
                "amount": 0,
                "message": "Reason is not allowed for this product category.",
            }

        delivered_on = order["delivered_on"]
        if delivered_on is None:
            return {
                "eligible": False,
                "amount": 0,
                "message": "Order has no delivery date.",
            }
        days_since_delivery = (
            self._today - date.fromisoformat(str(delivered_on))
        ).days
        allowed_days = 1 if category == "fresh" else 7
        if days_since_delivery > allowed_days:
            return {
                "eligible": False,
                "amount": 0,
                "message": "Refund window has expired.",
            }

        already_refunded = any(
            refund["order_id"] == canonical_id
            and refund["sku"].casefold() == normalized_sku
            for refund in self._refunds
        )
        if already_refunded:
            return {
                "eligible": False,
                "amount": 0,
                "message": "This item line has already been refunded.",
            }

        amount = int(item["qty"]) * int(item["price"])
        return {"eligible": True, "amount": amount, "message": "Refund eligible."}

    @_persistent
    def issue_refund(
        self, order_id: str, sku: str, reason: str
    ) -> RefundSuccess | OperationFailure:
        """Recheck refund rules and record a successful item-line refund."""
        eligibility = self.check_refund(order_id, sku, reason)
        if not eligibility["eligible"]:
            return {"ok": False, "error": eligibility["message"]}

        canonical_id = normalize_order_id(order_id)
        if canonical_id is None:
            return {"ok": False, "error": "Invalid order ID."}
        order = self._orders.get(canonical_id)
        if order is None:
            return {"ok": False, "error": "Order not found."}
        item = self._find_order_item(order, sku.strip())
        if item is None:
            return {"ok": False, "error": "Item not found in order."}

        refund_id = f"RF-{self._next_refund_number:04d}"
        refund: Refund = {
            "refund_id": refund_id,
            "order_id": canonical_id,
            "sku": str(item["sku"]),
            "reason": _normalize_reason(reason),
            "amount": eligibility["amount"],
        }
        self._refunds.append(refund)
        self._next_refund_number += 1
        return {
            "ok": True,
            "refund_id": refund_id,
            "amount": eligibility["amount"],
        }

    @_persistent
    def create_ticket(
        self,
        summary: str,
        category: str,
        priority: str,
        order_id: str | None = None,
    ) -> TicketSuccess | OperationFailure:
        """Validate and record an in-memory support ticket."""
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
        if order_id is not None:
            canonical_id = normalize_order_id(order_id)
            if canonical_id is None or canonical_id not in self._orders:
                return {
                    "ok": False,
                    "error": "Ticket order ID is invalid or unknown.",
                }

        ticket_id = f"T-{self._next_ticket_number:04d}"
        self._tickets.append(
            {
                "ticket_id": ticket_id,
                "summary": summary,
                "category": category,
                "priority": priority,
                "order_id": canonical_id,
            }
        )
        self._next_ticket_number += 1
        return {"ok": True, "ticket_id": ticket_id}

    @_persistent
    def list_tickets(self) -> list[Ticket]:
        """Return a copy of this store's ticket records."""
        return [ticket.copy() for ticket in self._tickets]

    @_persistent
    def list_refunds(self) -> list[Refund]:
        """Return a copy of this store's refund records."""
        return [refund.copy() for refund in self._refunds]
