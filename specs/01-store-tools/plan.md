# Plan: Store tools and privacy

- Spec: `specs/01-store-tools/spec.md`
- Branch: `feature/01-store-tools`

> This plan describes implementation of the approved behavior; any missing business rule must be added to the spec first.

## 1. Approach

Build deterministic, plain-Python store behavior around the supplied JSON files. Keep all mutable tickets, refunds, and sequences on each `Store` instance; do not add module-level data state. Centralize free-text PII redaction in `mask_pii`, while formatting order-phone values with the distinct partial mask required by R3. Test each contract boundary with fixed store dates and no model, network, or new dependency.

## 2. Files

| File | New or changed | What it does |
|---|---|---|
| `copilot/safety.py` | New | Define `mask_pii(text)` for the R5 labels. |
| `copilot/store.py` | New | Define `normalize_order_id(text)` and the `Store` contract for order, product, refund, and ticket operations. |
| `tests/test_store.py` | New | Offline acceptance tests for R1-R18, including parameterized PII and refund-matrix cases. |
| `data/orders.json` | Read only | Supplied synthetic order source; do not modify. |
| `data/products.json` | Read only | Supplied synthetic product source; do not modify. |

No dependency or settings changes are required.

## 3. Data

Load the supplied order and product records; do not write back to them. Join each order item to the product catalog to obtain the item's name and category. Calculate `line_total` as `qty * price`; preserve the supplied order totals and delivery fee.

Keep successful refunds and tickets in separate per-instance in-memory collections. Their public record shapes are:

```text
refund: {refund_id, order_id, sku, reason, amount}
ticket: {ticket_id, summary, category, priority, order_id}
```

Each new `Store` starts with empty collections and its own sequences beginning at 1. Identify an item line by its order ID and SKU, matching the method input contract. Store accepted refund reasons in the canonical underscore form.

## 4. Functions

| Function | Input | Output | Rules |
|---|---|---|---|
| `mask_pii(text)` | Text | Text with supported PII replaced by labels | R4-R5 |
| `normalize_order_id(text)` | Text | Canonical `QB-####` or `None` | R1 |
| `Store(data_dir="data", today=None)` | Data directory and optional date text | Isolated store instance | R18 |
| `store.get_order(order_id)` | ID in supported form | Exact public order projection or `None` | R1-R5 |
| `store.find_products(query)` | Search text | At most five product projections | R6 |
| `store.check_refund(order_id, sku, reason)` | Order, item, reason | `{eligible, amount, message}` | R7-R13 |
| `store.issue_refund(order_id, sku, reason)` | Order, item, reason | Success with ID/amount or failure with error | R7-R14 |
| `store.create_ticket(summary, category, priority, order_id=None)` | Ticket fields | Success with ID or failure with error | R15-R17 |
| `store.list_tickets()` | None | Ticket records | R17-R18 |
| `store.list_refunds()` | None | Refund records | R13-R14, R18 |

Implementation notes:

- Normalize IDs before order lookup and ticket/refund validation. Normalize SKUs and reasons case-insensitively without changing returned catalog/order casing.
- Use Python date arithmetic against the instance's `today`; delivery date is day 0 and the final allowed day is inclusive.
- Re-evaluate eligibility inside `issue_refund` immediately before mutating records or advancing the refund sequence.
- Product search matches a trimmed, case-folded query against product name or SKU, preserves catalog order, and returns only the contract fields.
- A successful issue marks the `(order_id, sku)` line as refunded. A mere `check_refund` call does not change refund state.
- Validate ticket inputs before allocating an ID or changing ticket state.
- Return only the exact keys specified by the technical contract from each public method.

## 5. Screens

Not applicable. This phase adds backend Python behavior only.

## 6. Test plan

All tests use supplied synthetic data or local synthetic strings, explicit dates, and no API key/network. Parameterized tests cover format/category matrices without duplicating setup.

| Test name | Checks criterion | Test file |
|---|---|---|
| `test_R1_normalizes_supported_order_id_forms` | R1-a; case, optional `#`, hyphen/space, outer whitespace | `tests/test_store.py` |
| `test_R1_rejects_malformed_order_ids` | R1-b | `tests/test_store.py` |
| `test_R2_returns_exact_order_projection_and_line_totals` | R2-a; required keys, catalog join, quantities/prices/totals | `tests/test_store.py` |
| `test_R2_unknown_order_returns_none` | R2-b | `tests/test_store.py` |
| `test_R3_partially_masks_order_phone` | R3-a; no complete number in result | `tests/test_store.py` |
| `test_R4_redacts_personal_data_in_delivery_note` | R4-a | `tests/test_store.py` |
| `test_R5_masks_supported_phone_formats` | R5-a; local and country-code variants with spaces/dashes | `tests/test_store.py` |
| `test_R5_masks_cnic_email_and_card_formats` | R5-a; grouped and contiguous card forms | `tests/test_store.py` |
| `test_R5_preserves_non_pii_text_order_ids_and_prices` | R5-b | `tests/test_store.py` |
| `test_R6_searches_name_and_sku_case_insensitively` | R6-a | `tests/test_store.py` |
| `test_R6_returns_at_most_five_and_empty_query_returns_none` | R6-b | `tests/test_store.py` |
| `test_R7_only_delivered_orders_are_refundable` | R7-a | `tests/test_store.py` |
| `test_R8_requires_order_sku_membership_case_insensitively` | R8-a | `tests/test_store.py` |
| `test_R9_normalizes_supported_reasons_and_rejects_others` | R9-a, R9-b | `tests/test_store.py` |
| `test_R10_reason_category_matrix` | R10-a; all 24 category/reason combinations | `tests/test_store.py` |
| `test_R11_fresh_day_one_is_inclusive_and_day_two_is_late` | R11-a, R11-b | `tests/test_store.py` |
| `test_R11_other_categories_day_seven_is_inclusive_and_day_eight_is_late` | R11-c | `tests/test_store.py` |
| `test_R12_refund_amount_is_full_item_line_without_delivery_fee` | R12-a | `tests/test_store.py` |
| `test_R13_refunded_line_is_rejected_but_check_does_not_consume_line` | R13-a, R13-b | `tests/test_store.py` |
| `test_R14_rechecks_rules_and_refusal_does_not_allocate_refund_id` | R14-a, R14-b | `tests/test_store.py` |
| `test_R15_validates_ticket_summary_and_optional_order_id` | R15-a, R15-b | `tests/test_store.py` |
| `test_R16_accepts_only_supported_ticket_categories_and_priorities` | R16-a | `tests/test_store.py` |
| `test_R17_ticket_ids_are_sequential_and_records_have_exact_fields` | R17-a | `tests/test_store.py` |
| `test_R18_store_instances_have_isolated_empty_state_and_sequences` | R18-a | `tests/test_store.py` |
| `test_TC01_uses_configured_date_when_store_date_is_omitted` | TC-01-a | `tests/test_store.py` |

## 7. Risks

- **PII regex over-matching:** Keep patterns bounded to the specified formats and test that nearby order IDs, prices, and ordinary text remain unchanged.
- **PII regex under-matching:** Parameterize local/country-code phone forms, CNIC, email, and grouped/contiguous card values.
- **Date off-by-one:** Use fixed `today` values and explicit day-0/day-1/day-2/day-7/day-8 test cases.
- **Duplicate refund under alternate casing:** Use canonical order/SKU identity for duplicate detection and test case-insensitive inputs.
- **Sequence gaps after refusals:** Allocate IDs only after validation succeeds; test failed-then-successful attempts.
- **Cross-store leakage:** Keep all collections and counters per instance; test two independent stores.
- **Data/contract drift:** Treat supplied JSON as read-only and verify result keys against `TECH-REQUIREMENTS.md` section 4.
