"""Durable customer handovers and terminal-only staff actions."""

import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any
from copilot.logs import log_event, redact_text
from copilot.store import Store, _TICKET_CATEGORIES
from copilot.triage import _SAFETY_PATTERN, _LEGAL_PATTERN, triage_message

REASONS = {
    "not_found": "normal",
    "asked_for_human": "normal",
    "refund_review": "high",
    "safety": "urgent",
    "legal": "high",
    "chat_flagged": "high",
    "tool_error": "normal",
}
MOVES = {
    "open": {"in_progress", "waiting_on_customer", "resolved"},
    "in_progress": {"waiting_on_customer", "resolved"},
    "waiting_on_customer": {"in_progress", "resolved"},
    "resolved": {"closed", "in_progress"},
    "closed": set(),
}
STATUSES = frozenset(MOVES)
PRIORITIES = ("low", "normal", "high", "urgent")


def detect_handover(text: str) -> str | None:
    if _SAFETY_PATTERN.search(text):
        return "safety"
    if _LEGAL_PATTERN.search(text):
        return "legal"
    if re.search(
        r"\b(human|real person|talk to someone|talk to a person|customer care|manager|"
        r"(agent|insaan|kisi|banday) se baat)\b",
        " ".join(text.lower().split()),
    ):
        return "asked_for_human"
    return None


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def error(message: str) -> dict:
    return dict(ok=False, error=message)


class TicketDesk:
    def __init__(
        self,
        db_path: str | Path = ":memory:",
        model: Any = None,
        log_path: str | None = None,
    ) -> None:
        Path(db_path).parent.mkdir(exist_ok=True, parents=True)
        self.db = sqlite3.connect(db_path, check_same_thread=False, timeout=10)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS cases(id TEXT PRIMARY KEY,record TEXT NOT NULL)"
        )
        self.lock = RLock()
        self.model = model
        self.log_path = log_path

    def event(self, cid: str, name: str, **fields: Any) -> None:
        if self.log_path:
            log_event(self.log_path, name, customer_id=cid, **fields)

    def _all(self) -> list[dict]:
        with self.lock:
            return [
                json.loads(r[0])
                for r in self.db.execute("SELECT record FROM cases ORDER BY rowid")
            ]

    def get(self, ticket_id: str) -> dict | None:
        with self.lock:
            row = self.db.execute(
                "SELECT record FROM cases WHERE id=?", (ticket_id,)
            ).fetchone()
            return json.loads(row[0]) if row else None

    def _save(self, t: dict) -> None:
        t["updated_at"] = now()
        self.db.execute(
            "INSERT INTO cases VALUES (?,?) ON CONFLICT(id) DO UPDATE SET record=excluded.record",
            (t["ticket_id"], json.dumps(t)),
        )

    def create(
        self,
        customer_id: str,
        reason: str,
        summary: str,
        category: str = "other",
        priority: str | None = None,
        order_id: str | None = None,
        chat_summary: str = "",
        refund: dict | None = None,
    ) -> dict:
        if (
            reason not in REASONS
            or not summary.strip()
            or len(summary) > 200
            or category not in _TICKET_CATEGORIES
            or priority is not None
            and priority not in PRIORITIES
        ):
            return error("Invalid ticket fields.")
        if reason == "refund_review" and not refund:
            return error("Missing refund details.")
        summary = redact_text(summary)[:200]
        chat_summary = redact_text(chat_summary or summary)[:500]
        language, needs_human = "unknown", True
        priority = max(REASONS[reason], priority or "low", key=PRIORITIES.index)
        if self.model is not None:
            try:
                triage = triage_message(chat_summary, self.model)
                language, needs_human = triage.language, triage.needs_human
                category = "refund" if refund else triage.category
                summary = redact_text(triage.summary) or summary
                priority = max(priority, triage.priority, key=PRIORITIES.index)
            except Exception:
                pass  # Keep the reason defaults even when classification is unavailable.
        with self.lock, self.db:
            self.db.execute("BEGIN IMMEDIATE")
            tickets = self._all()
            t = next(
                (
                    r
                    for r in tickets
                    if r["customer_id"] == customer_id
                    and r["status"] not in ("resolved", "closed")
                    and r["order_id"] == order_id
                    and (order_id or r["reason"] == reason)
                ),
                None,
            )
            existing = t is not None
            if existing:
                t["internal_note"] += f"\n{reason}: {summary}"
                t["priority"] = max(t["priority"], priority, key=PRIORITIES.index)
                if refund and t["sku"] and t["sku"] != refund["sku"]:
                    return error("Another item is under review for this order.")
            else:
                t = dict(
                    ticket_id=f"T-{len(tickets) + 1:04d}",
                    customer_id=customer_id,
                    reason=reason,
                    summary=summary,
                    chat_summary=chat_summary,
                    category=category,
                    priority=priority,
                    order_id=order_id,
                    status="open",
                    created_at=now(),
                    staff_reply="",
                    internal_note="",
                    language=language,
                    needs_human=needs_human,
                    sku=None,
                    amount=None,
                    refund_reason=None,
                )
            if refund:
                t.update(
                    reason="refund_review",
                    category="refund",
                    sku=refund["sku"],
                    amount=refund["amount"],
                    refund_reason=refund["refund_reason"],
                )
            self._save(t)
        tid = t["ticket_id"]
        self.event(
            customer_id,
            "ticket_updated" if existing else "ticket_created",
            ticket_id=tid,
            reason=reason,
            priority=t["priority"],
            status=t["status"],
        )
        self.event(customer_id, "escalated", ticket_id=tid, reason=reason)
        return dict(ok=True, ticket_id=tid, status=t["status"], existing=existing)

    def for_customer(self, customer_id: str) -> list[dict]:
        return [
            {
                k: t[k]
                for k in ("ticket_id", "status", "summary", "order_id", "staff_reply")
            }
            for t in self._all()
            if t["customer_id"] == customer_id
        ]

    def open_tickets(self) -> list[dict]:
        return sorted(
            (t for t in self._all() if t["status"] not in ("resolved", "closed")),
            key=lambda t: (-PRIORITIES.index(t["priority"]), t["created_at"]),
        )

    def _update(
        self,
        tid: str,
        status: str | None = None,
        reply: str | None = None,
        note: str | None = None,
    ) -> dict:
        with self.lock, self.db:
            self.db.execute("BEGIN IMMEDIATE")
            t = self.get(tid)
            if not t:
                return error("Unknown ticket.")
            if status is not None:
                if status not in MOVES[t["status"]] and not (
                    reply and status == t["status"] == "waiting_on_customer"
                ):
                    return error("Invalid status change.")
                t["status"] = status
            if reply:
                t["staff_reply"] = redact_text(reply)
            if note:
                t["internal_note"] = (
                    t["internal_note"] + "\n" + redact_text(note)
                ).strip()
            self._save(t)
        self.event(
            t["customer_id"], "ticket_updated", ticket_id=tid, status=t["status"]
        )
        return {"ok": True}

    def set_status(self, ticket_id: str, status: str) -> dict:
        return self._update(ticket_id, status)

    def reply(self, ticket_id: str, text: str) -> dict:
        return self._update(ticket_id, "waiting_on_customer", reply=text)

    def add_note(self, ticket_id: str, text: str) -> dict:
        return self._update(ticket_id, note=text)

    def request_refund(
        self, store: Store, cid: str, oid: str, sku: str, reason: str
    ) -> dict:
        check = store.check_refund(oid, sku, reason)
        if not check["eligible"]:
            return dict(result="refused", message=check["message"])
        amount = check["amount"]
        if amount > 1000:
            ticket = self.create(
                cid,
                "refund_review",
                f"Refund for {oid} {sku}: {reason}",
                "refund",
                order_id=oid,
                refund=dict(sku=sku, amount=amount, refund_reason=reason),
            )
            if not ticket["ok"]:
                return dict(result="refused", message=ticket["error"])
            self.event(
                cid, "refund_ticket", ticket_id=ticket["ticket_id"], amount=amount
            )
            return dict(
                result="ticket",
                ticket_id=ticket["ticket_id"],
                status=ticket["status"],
                amount=amount,
            )
        paid = store.issue_refund(oid, sku, reason)
        if not paid["ok"]:
            return dict(result="refused", message=paid["error"])
        self.event(cid, "refund_paid", refund_id=paid["refund_id"], amount=amount)
        return dict(result="paid", refund_id=paid["refund_id"], amount=amount)


def _pending(t: dict | None) -> bool:
    return bool(
        t
        and t["reason"] == "refund_review"
        and t["status"] not in ("closed", "resolved")
    )


def approve_refund_ticket(desk: TicketDesk, store: Store, ticket_id: str) -> dict:
    with desk.lock:
        t = desk.get(ticket_id)
        if not _pending(t):
            return error("No pending refund.")
        paid = store.issue_refund(t["order_id"], t["sku"], t["refund_reason"])
        if paid["ok"]:
            desk._update(
                ticket_id,
                "resolved",
                reply=f"Paid Rs {paid['amount']} ({paid['refund_id']}).",
            )
            desk.event(
                t["customer_id"],
                "refund_paid",
                refund_id=paid["refund_id"],
                amount=paid["amount"],
            )
        return paid


def reject_refund_ticket(desk: TicketDesk, ticket_id: str, reason: str) -> dict:
    with desk.lock:
        if not reason.strip() or not _pending(desk.get(ticket_id)):
            return error("A pending refund and reason are required.")
        return desk._update(ticket_id, "resolved", reply=reason)
