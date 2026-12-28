import pytest
from copilot.tickets import (
    TicketDesk,
    detect_handover,
    approve_refund_ticket,
    reject_refund_ticket,
)
from copilot.store import Store


@pytest.fixture
def desk() -> TicketDesk:
    return TicketDesk()


def test_T1_restart(tmp_path) -> None:
    db = tmp_path / "records"
    TicketDesk(db).create("a", "legal", "help")
    assert TicketDesk(db).get("T-0001")["summary"] == "help"
    store = Store(db_path=db)
    assert store.issue_refund("QB-1001", "F-102", "expired")["ok"]
    assert not Store(db_path=db).issue_refund("QB-1001", "F-102", "expired")["ok"]


def test_T2_size(desk) -> None:
    assert not desk.create("a", "legal", "x" * 201)["ok"]
    desk.create("a", "legal", "short", chat_summary="x" * 550)
    assert len(desk.get("T-0001")["chat_summary"]) == 500


def test_T3_moves(desk) -> None:
    desk.create("a", "legal", "help")
    assert not desk.set_status("T-0001", "closed")["ok"]
    for status in ["in_progress", "waiting_on_customer", "resolved", "closed"]:
        assert desk.set_status("T-0001", status)["ok"]
    assert not desk.set_status("T-0001", "in_progress")["ok"]


@pytest.mark.parametrize(
    "text,reason",
    [
        ("manager fire police", "safety"),
        ("manager court", "legal"),
        ("REAL   PERSON", "asked_for_human"),
        ("agent se baat", "asked_for_human"),
        ("hi", None),
    ],
)
def test_T4_T5_detection(text, reason) -> None:
    assert detect_handover(text) == reason


def test_T6_priority(desk) -> None:
    desk.create("a", "safety", "help", priority="low")
    assert desk.open_tickets()[0]["priority"] == "urgent"


def test_T7_merge(desk) -> None:
    desk.create("a", "legal", "help", order_id="QB-1001")
    assert desk.create("a", "safety", "fire", order_id="QB-1001")["existing"]
    assert "fire" in desk.get("T-0001")["internal_note"]


def test_T8_small(desk) -> None:
    store = Store()
    args = (store, "C-101", "QB-1001", "F-102", "damaged")
    assert desk.request_refund(*args)["amount"] == 520
    assert desk.request_refund(*args)["result"] == "refused"


def test_T8_review(desk) -> None:
    store = Store()
    assert (
        desk.request_refund(store, "C-103", "QB-1003", "E-401", "not_working")["result"]
        == "ticket"
    )
    assert not store.list_refunds()
    assert approve_refund_ticket(desk, store, "T-0001")["amount"] == 6500
    assert not approve_refund_ticket(desk, store, "T-0001")["ok"]


def test_T10_private(desk) -> None:
    desk.create("a", "legal", "help")
    desk.add_note("T-0001", "hidden")
    assert not desk.for_customer("b")
    assert "hidden" not in str(desk.for_customer("a"))


def test_T11_reply(desk) -> None:
    desk.create("a", "legal", "help")
    desk.reply("T-0001", "hello")
    assert desk.for_customer("a")[0]["status"] == "waiting_on_customer"


def test_T11_reject(desk) -> None:
    desk.request_refund(Store(), "C-103", "QB-1003", "E-401", "not_working")
    assert reject_refund_ticket(desk, "T-0001", "reason")["ok"]
    assert desk.get("T-0001")["status"] == "resolved"
