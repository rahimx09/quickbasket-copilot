"""Offline acceptance tests for the store and privacy contracts."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from copilot.safety import mask_pii
from copilot.store import Store, normalize_order_id


@pytest.fixture
def store() -> Store:
    return Store(today="2026-12-21")


def _write_test_data(data_dir: Path, note: str) -> Path:
    source_dir = Path(__file__).resolve().parents[1] / "data"
    orders = json.loads((source_dir / "orders.json").read_text(encoding="utf-8"))
    products = json.loads(
        (source_dir / "products.json").read_text(encoding="utf-8")
    )
    orders[0]["note"] = note
    data_dir.mkdir()
    (data_dir / "orders.json").write_text(
        json.dumps(orders), encoding="utf-8"
    )
    (data_dir / "products.json").write_text(
        json.dumps(products), encoding="utf-8"
    )
    return data_dir


@pytest.mark.parametrize(
    "raw_order_id",
    ["QB-1001", "qb1001", "QB 1001", "#qb-1001", "  #QB 1001  "],
)
def test_R1_normalizes_supported_order_id_forms(raw_order_id: str) -> None:
    assert normalize_order_id(raw_order_id) == "QB-1001"


@pytest.mark.parametrize(
    "raw_order_id",
    ["QB-123", "QB10010", "order 1001", "#qb--1001", "QX-1001"],
)
def test_R1_rejects_malformed_order_ids(raw_order_id: str) -> None:
    assert normalize_order_id(raw_order_id) is None


def test_R2_returns_exact_order_projection_and_line_totals(store: Store) -> None:
    order = store.get_order("QB-1001")

    assert order is not None
    assert set(order) == {
        "order_id",
        "customer_name",
        "phone",
        "area",
        "note",
        "status",
        "placed_on",
        "delivered_on",
        "items",
        "delivery_fee",
        "total",
    }
    assert order["order_id"] == "QB-1001"
    assert order["items"] == [
        {
            "sku": "F-102",
            "name": "Fresh milk (1 litre)",
            "category": "fresh",
            "qty": 2,
            "price": 260,
            "line_total": 520,
        },
        {
            "sku": "G-201",
            "name": "Basmati rice (5 kg)",
            "category": "grocery",
            "qty": 1,
            "price": 2350,
            "line_total": 2350,
        },
    ]
    assert order["delivery_fee"] == 150
    assert order["total"] == 3020
    assert all(
        set(item)
        == {"sku", "name", "category", "qty", "price", "line_total"}
        for item in order["items"]
    )


def test_R2_unknown_order_returns_none(store: Store) -> None:
    assert store.get_order("QB-9999") is None


def test_R3_partially_masks_order_phone(store: Store) -> None:
    order = store.get_order("QB-1001")

    assert order is not None
    assert order["phone"] == "0300-*****67"
    assert "0300-1234567" not in repr(order)


def test_R4_redacts_personal_data_in_delivery_note(tmp_path: Path) -> None:
    data_dir = _write_test_data(
        tmp_path / "data",
        (
            "Call 0300-1234567; CNIC 12345-1234567-1; "
            "email buyer@example.com; card 4111 1111 1111 1111."
        ),
    )
    order = Store(data_dir=data_dir, today="2026-12-21").get_order("QB-1001")

    assert order is not None
    assert order["note"] == (
        "Call [PHONE]; CNIC [CNIC]; email [EMAIL]; card [CARD]."
    )
    assert "0300-1234567" not in repr(order)
    assert "12345-1234567-1" not in repr(order)
    assert "buyer@example.com" not in repr(order)
    assert "4111 1111 1111 1111" not in repr(order)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("0300-1234567", "[PHONE]"),
        ("03001234567", "[PHONE]"),
        ("03 00 123 4567", "[PHONE]"),
        ("+92 300 1234567", "[PHONE]"),
        ("+923001234567", "[PHONE]"),
        ("+92-300-123-4567", "[PHONE]"),
    ],
)
def test_R5_masks_supported_phone_formats(text: str, expected: str) -> None:
    assert mask_pii(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("12345-1234567-1", "[CNIC]"),
        ("buyer@example.com", "[EMAIL]"),
        ("4111111111111111", "[CARD]"),
        ("4111 1111 1111 1111", "[CARD]"),
        ("4111-1111-1111-1111", "[CARD]"),
    ],
)
def test_R5_masks_cnic_email_and_card_formats(
    text: str, expected: str
) -> None:
    assert mask_pii(text) == expected


def test_R5_preserves_non_pii_text_order_ids_and_prices() -> None:
    text = "Order QB-1001 costs Rs 150; item price is 260."

    assert mask_pii(text) == text


def test_R6_searches_name_and_sku_case_insensitively(store: Store) -> None:
    by_name = store.find_products("bAnAnA")
    by_sku = store.find_products("f-101")

    assert by_name == by_sku
    assert by_sku == [
        {
            "sku": "F-101",
            "name": "Bananas (1 dozen)",
            "category": "fresh",
            "price": 220,
            "in_stock": True,
        }
    ]
    assert set(by_sku[0]) == {"sku", "name", "category", "price", "in_stock"}


def test_R6_returns_at_most_five_and_empty_query_returns_none(
    store: Store,
) -> None:
    assert len(store.find_products("f-10")) == 5
    assert store.find_products("") == []
    assert store.find_products("   ") == []
    assert store.find_products("no such catalog item") == []


def test_R7_only_delivered_orders_are_refundable(store: Store) -> None:
    delivered = store.check_refund("QB-1001", "F-102", "damaged")
    undelivered = store.check_refund("QB-1005", "G-202", "changed_mind")

    assert set(delivered) == {"eligible", "amount", "message"}
    assert set(undelivered) == {"eligible", "amount", "message"}
    assert delivered["eligible"] is True
    assert undelivered["eligible"] is False
    assert undelivered["amount"] == 0


def test_R8_requires_order_sku_membership_case_insensitively(
    store: Store,
) -> None:
    matching_sku = store.check_refund("QB-1001", "f-102", "damaged")
    missing_sku = store.check_refund("QB-1001", "F-101", "damaged")

    assert matching_sku["eligible"] is True
    assert matching_sku["amount"] == 520
    assert missing_sku["eligible"] is False
    assert missing_sku["amount"] == 0


@pytest.mark.parametrize(
    ("order_id", "sku", "reason"),
    [
        ("QB-1001", "G-201", "Wrong item"),
        ("QB-1003", "E-401", "NOT-WORKING"),
        ("QB-1001", "G-201", "changed mind"),
    ],
)
def test_R9_normalizes_supported_reasons(
    order_id: str, sku: str, reason: str
) -> None:
    result = Store(today="2026-12-21").check_refund(order_id, sku, reason)

    assert result["eligible"] is True
    assert result["amount"] > 0


def test_R9_rejects_unsupported_reason(store: Store) -> None:
    result = store.check_refund("QB-1001", "G-201", "lost")

    assert result["eligible"] is False
    assert result["amount"] == 0


@pytest.mark.parametrize(
    ("order_id", "sku", "delivered_on", "reason", "eligible"),
    [
        ("QB-1001", "F-102", "2026-12-20", "damaged", True),
        ("QB-1001", "F-102", "2026-12-20", "wrong_item", True),
        ("QB-1001", "F-102", "2026-12-20", "missing", True),
        ("QB-1001", "F-102", "2026-12-20", "expired", True),
        ("QB-1001", "F-102", "2026-12-20", "not_working", False),
        ("QB-1001", "F-102", "2026-12-20", "changed_mind", False),
        ("QB-1001", "G-201", "2026-12-20", "damaged", True),
        ("QB-1001", "G-201", "2026-12-20", "wrong_item", True),
        ("QB-1001", "G-201", "2026-12-20", "missing", True),
        ("QB-1001", "G-201", "2026-12-20", "expired", True),
        ("QB-1001", "G-201", "2026-12-20", "not_working", False),
        ("QB-1001", "G-201", "2026-12-20", "changed_mind", True),
        ("QB-1004", "H-301", "2026-12-13", "damaged", True),
        ("QB-1004", "H-301", "2026-12-13", "wrong_item", True),
        ("QB-1004", "H-301", "2026-12-13", "missing", True),
        ("QB-1004", "H-301", "2026-12-13", "expired", False),
        ("QB-1004", "H-301", "2026-12-13", "not_working", False),
        ("QB-1004", "H-301", "2026-12-13", "changed_mind", True),
        ("QB-1003", "E-401", "2026-12-14", "damaged", True),
        ("QB-1003", "E-401", "2026-12-14", "wrong_item", True),
        ("QB-1003", "E-401", "2026-12-14", "missing", True),
        ("QB-1003", "E-401", "2026-12-14", "expired", False),
        ("QB-1003", "E-401", "2026-12-14", "not_working", True),
        ("QB-1003", "E-401", "2026-12-14", "changed_mind", False),
    ],
)
def test_R10_reason_category_matrix(
    order_id: str,
    sku: str,
    delivered_on: str,
    reason: str,
    eligible: bool,
) -> None:
    result = Store(today=delivered_on).check_refund(order_id, sku, reason)

    assert result["eligible"] is eligible
    if eligible:
        assert result["amount"] > 0
    else:
        assert result["amount"] == 0


def test_R11_fresh_day_one_is_inclusive_and_day_two_is_late() -> None:
    day_one = Store(today="2026-12-21").check_refund(
        "QB-1001", "F-102", "damaged"
    )
    day_two = Store(today="2026-12-21").check_refund(
        "QB-1002", "F-104", "expired"
    )

    assert day_one["eligible"] is True
    assert day_two["eligible"] is False
    assert day_two["amount"] == 0


def test_R11_other_categories_day_seven_is_inclusive_and_day_eight_is_late(
    store: Store,
) -> None:
    day_seven = store.check_refund("QB-1003", "E-401", "damaged")
    day_eight = store.check_refund("QB-1004", "H-301", "damaged")

    assert day_seven["eligible"] is True
    assert day_eight["eligible"] is False
    assert day_eight["amount"] == 0


def test_R12_refund_amount_is_full_item_line_without_delivery_fee(
    store: Store,
) -> None:
    result = store.check_refund("QB-1001", "F-102", "damaged")

    assert result["eligible"] is True
    assert result["amount"] == 2 * 260
    assert result["amount"] != 2 * 260 + 150


def test_R13_refunded_line_is_rejected_but_check_does_not_consume_line() -> None:
    store = Store(today="2026-12-21")
    before_issue = store.check_refund("QB-1001", "F-102", "damaged")
    still_eligible = store.check_refund("QB-1001", "F-102", "damaged")
    issued = store.issue_refund("QB-1001", "F-102", "damaged")
    after_issue = store.check_refund("QB-1001", "F-102", "damaged")
    duplicate_issue = store.issue_refund("QB-1001", "F-102", "damaged")

    assert before_issue["eligible"] is True
    assert still_eligible["eligible"] is True
    assert issued == {"ok": True, "refund_id": "RF-0001", "amount": 520}
    assert after_issue["eligible"] is False
    assert after_issue["amount"] == 0
    assert duplicate_issue["ok"] is False
    assert len(store.list_refunds()) == 1
    assert set(store.list_refunds()[0]) == {
        "refund_id",
        "order_id",
        "sku",
        "reason",
        "amount",
    }


def test_R14_rechecks_rules_and_refusal_does_not_allocate_refund_id() -> None:
    store = Store(today="2026-12-21")
    initially_eligible = store.check_refund("QB-1001", "F-102", "damaged")
    invalid_attempt = store.issue_refund("QB-1001", "F-102", "lost")
    first_success = store.issue_refund("QB-1001", "F-102", "damaged")
    duplicate_after_prior_check = store.issue_refund(
        "QB-1001", "F-102", "damaged"
    )
    second_success = store.issue_refund("QB-1001", "G-201", "wrong_item")

    assert initially_eligible["eligible"] is True
    assert invalid_attempt["ok"] is False
    assert set(invalid_attempt) == {"ok", "error"}
    assert first_success == {
        "ok": True,
        "refund_id": "RF-0001",
        "amount": 520,
    }
    assert duplicate_after_prior_check["ok"] is False
    assert second_success == {
        "ok": True,
        "refund_id": "RF-0002",
        "amount": 2350,
    }
    assert [refund["refund_id"] for refund in store.list_refunds()] == [
        "RF-0001",
        "RF-0002",
    ]


@pytest.mark.parametrize("summary", ["x", "x" * 200])
def test_R15_accepts_ticket_summary_length_boundaries(summary: str) -> None:
    result = Store(today="2026-12-21").create_ticket(
        summary, "other", "normal"
    )

    assert result["ok"] is True


@pytest.mark.parametrize("summary", ["", "x" * 201])
def test_R15_rejects_ticket_summary_outside_length_boundaries(
    summary: str,
) -> None:
    store = Store(today="2026-12-21")

    assert store.create_ticket(summary, "other", "normal")["ok"] is False
    assert store.list_tickets() == []


def test_R15_normalizes_and_validates_optional_ticket_order_id() -> None:
    store = Store(today="2026-12-21")
    valid = store.create_ticket(
        "Please follow up", "complaint", "high", "#qb 1001"
    )
    invalid_syntax = store.create_ticket(
        "Invalid order", "complaint", "high", "order 1001"
    )
    unknown_order = store.create_ticket(
        "Unknown order", "complaint", "high", "QB-9999"
    )
    ticket = store.list_tickets()[0]

    assert valid == {"ok": True, "ticket_id": "T-0001"}
    assert ticket["order_id"] == "QB-1001"
    assert invalid_syntax["ok"] is False
    assert set(invalid_syntax) == {"ok", "error"}
    assert unknown_order["ok"] is False
    assert set(unknown_order) == {"ok", "error"}
    assert len(store.list_tickets()) == 1


@pytest.mark.parametrize(
    ("category", "priority"),
    [
        (category, priority)
        for category in [
            "order_status",
            "refund",
            "delivery_problem",
            "product_question",
            "complaint",
            "other",
        ]
        for priority in ["low", "normal", "high", "urgent"]
    ],
)
def test_R16_accepts_supported_ticket_categories_and_priorities(
    category: str, priority: str
) -> None:
    result = Store(today="2026-12-21").create_ticket(
        "Please follow up", category, priority
    )

    assert result["ok"] is True


@pytest.mark.parametrize(
    ("category", "priority"),
    [("unsupported", "normal"), ("other", "critical")],
)
def test_R16_rejects_unsupported_ticket_categories_and_priorities(
    category: str, priority: str
) -> None:
    store = Store(today="2026-12-21")

    assert (
        store.create_ticket("Please follow up", category, priority)["ok"]
        is False
    )
    assert store.list_tickets() == []


def test_R17_ticket_ids_are_sequential_and_records_have_exact_fields() -> None:
    store = Store(today="2026-12-21")
    first = store.create_ticket("First issue", "other", "normal")
    second = store.create_ticket("Second issue", "refund", "high", "QB-1001")
    tickets = store.list_tickets()

    assert first == {"ok": True, "ticket_id": "T-0001"}
    assert second == {"ok": True, "ticket_id": "T-0002"}
    assert [ticket["ticket_id"] for ticket in tickets] == ["T-0001", "T-0002"]
    assert all(
        set(ticket)
        == {"ticket_id", "summary", "category", "priority", "order_id"}
        for ticket in tickets
    )


def test_R18_store_instances_have_isolated_empty_state_and_sequences() -> None:
    first_store = Store(today="2026-12-20")
    second_store = Store(today="2026-12-20")

    assert first_store.list_tickets() == []
    assert first_store.list_refunds() == []
    assert second_store.list_tickets() == []
    assert second_store.list_refunds() == []

    first_ticket = first_store.create_ticket("Follow up", "other", "normal")
    first_refund = first_store.issue_refund(
        "QB-1001", "F-102", "damaged"
    )

    assert first_ticket == {"ok": True, "ticket_id": "T-0001"}
    assert first_refund == {
        "ok": True,
        "refund_id": "RF-0001",
        "amount": 520,
    }
    assert second_store.list_tickets() == []
    assert second_store.list_refunds() == []
    assert second_store.create_ticket("Independent", "other", "normal") == {
        "ok": True,
        "ticket_id": "T-0001",
    }
    assert second_store.issue_refund(
        "QB-1001", "F-102", "damaged"
    ) == {
        "ok": True,
        "refund_id": "RF-0001",
        "amount": 520,
    }


def test_TC01_uses_configured_date_when_store_date_is_omitted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("copilot.store.store_today", lambda: "2026-12-21")
    store = Store()

    assert store.check_refund("QB-1001", "F-102", "damaged")["eligible"] is True
