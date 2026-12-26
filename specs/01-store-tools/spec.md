# Specification: Store tools and privacy

- Feature: 01 Store tools and privacy
- Branch: `feature/01-store-tools`
- Status: Draft
- Source of truth: `CLIENT-BRIEF.md` R1-R18 and `TECH-REQUIREMENTS.md` section 4.

> This specification describes the required behavior and why. Implementation details belong in `plan.md`.

## 1. Goal

Support staff need accurate order and product facts, safe refund decisions, and a way to escalate unresolved cases. Store behavior must be deterministic, protect personal data, and never rely on an AI decision to enforce money rules.

## 2. User stories

- As a support staff member, I want to look up an order using the ID a customer typed, so that I can give accurate order details without exposing the full phone number.
- As a support staff member, I want to search the supplied catalog, so that I can answer product questions with current prices and stock status.
- As a support staff member, I want refund eligibility and amount checked consistently, so that no ineligible or duplicate refund is issued.
- As a support staff member, I want to create and list tickets, so that unresolved customer issues can be handled by a person.
- As a customer, I want personal data in my delivery note hidden, so that it is not repeated unnecessarily.

## 3. Rules

- **R1:** Accept order IDs in the supplied forms, including case differences, an optional leading `#`, and a space or hyphen between `QB` and the four digits. Return the canonical `QB-####` form; reject anything else.
- **R2:** A known order lookup includes its ID, customer name, masked phone, area, privacy-filtered delivery note, status, placed and delivered dates, item details, delivery fee, and total. Each item includes its SKU, name, category, quantity, unit price, and line total. An unknown order has no result.
- **R3:** An order's phone is never shown in full. Keep its first four and last two digits and replace the middle digits with asterisks, formatted like `0300-*****67`.
- **R4:** Hide personal data in delivery notes before returning an order.
- **R5:** Replace supported Pakistan phone numbers, CNICs, email addresses, and 16-digit card numbers with `[PHONE]`, `[CNIC]`, `[EMAIL]`, and `[CARD]`, respectively. Leave unrelated text, order IDs, and prices unchanged.
- **R6:** Search product name and SKU by case-insensitive substring. Return no more than five product records with SKU, name, category, price, and stock status. An empty query returns no results.
- **R7:** Only delivered orders can receive a refund.
- **R8:** The requested SKU must be present in that order; SKU matching is case-insensitive.
- **R9:** Accept only `damaged`, `wrong_item`, `missing`, `expired`, `not_working`, or `changed_mind`. Normalize capitalization and spaces or hyphens used in place of underscores; reject all other reasons.
- **R10:** Apply the complete category/reason matrix below:

  | Reason | Fresh | Grocery | Household | Electronics |
  |---|---:|---:|---:|---:|
  | damaged | Yes | Yes | Yes | Yes |
  | wrong_item | Yes | Yes | Yes | Yes |
  | missing | Yes | Yes | Yes | Yes |
  | expired | Yes | Yes | No | No |
  | not_working | No | No | No | Yes |
  | changed_mind | No | Yes | Yes | No |

- **R11:** Count elapsed calendar days from delivery, with delivery day as day 0. Fresh items have a one-day limit; every other category has a seven-day limit. The final day is included.
- **R12:** Refund only the requested item's full line amount (`qty × price`). Never include the delivery fee.
- **R13:** An order/SKU item line can be refunded once only.
- **R14:** Recheck every refund rule at issue time. Successful refunds receive sequential `RF-0001`, `RF-0002`, ... IDs. A refused attempt does not consume an ID.
- **R15:** A ticket summary must contain 1-200 characters. Category and priority are required. An optional order ID must identify an existing order.
- **R16:** Ticket categories are `order_status`, `refund`, `delivery_problem`, `product_question`, `complaint`, and `other`. Priorities are `low`, `normal`, `high`, and `urgent`.
- **R17:** Successful tickets receive sequential `T-0001`, `T-0002`, ... IDs.
- **R18:** Every store starts with no tickets or refunds and maintains its own independent ticket/refund records and sequences.
- **TC-01:** When no explicit store date is provided, use the configured `STORE_TODAY` value through the setup contract.

## 4. Acceptance criteria

- **R1-a:** Given `qb1001`, `QB 1001`, and `#qb-1001`, when each is normalized, then each result is `QB-1001`.
- **R1-b:** Given malformed IDs such as `QB-123`, `QB-10010`, and `order 1001`, when normalized, then each result is `None`.
- **R2-a:** Given supplied order `QB-1001`, when it is looked up, then the result has exactly the required order fields and item fields, with `F-102` line total `520` and `G-201` line total `2350`.
- **R2-b:** Given a syntactically valid but unknown ID, when looked up, then the result is `None`.
- **R3-a:** Given stored phone `0300-1234567`, when `QB-1001` is returned, then the phone is `0300-*****67` and the original full number does not appear in the returned record.
- **R4-a:** Given a delivery note containing supported personal data, when its order is returned, then the note contains replacement labels rather than the original personal data.
- **R5-a:** Given local and `+92` phone formats, a CNIC, an email, and a 16-digit card number (contiguous or grouped), when text is masked, then each value is replaced with its corresponding label.
- **R5-b:** Given ordinary words, an order ID, and a price next to supported personal data, when text is masked, then those unrelated values remain unchanged.
- **R6-a:** Given the supplied catalog, when searching `banana` or `f-101` in any letter case, then the matching product is returned with exactly the required public fields.
- **R6-b:** Given a query matching more than five catalog records, when searched, then no more than five are returned; given an empty or whitespace-only query, then no results are returned.
- **R7-a:** Given delivered `QB-1001` and undelivered `QB-1005`, when each is checked for an otherwise valid item/reason, then only the delivered order can be eligible.
- **R8-a:** Given `QB-1001` and `F-102`, when checked with `f-102`, then SKU case does not change membership; given `F-101`, which is not in that order, then the refund is refused with amount `0`.
- **R9-a:** Given `Wrong item`, `NOT-WORKING`, and `changed mind`, when checked, then they normalize to their supported reason values.
- **R9-b:** Given an unsupported reason such as `lost`, when checked, then it is refused with amount `0`.
- **R10-a:** Given each category and each of the six reasons, when checked on an otherwise eligible delivered item, then eligibility matches every cell of the R10 matrix.
- **R11-a:** Given fresh `QB-1001/F-102` delivered on 2026-12-20 and store date 2026-12-21, when checked for `damaged`, then the day-1 boundary is eligible.
- **R11-b:** Given fresh `QB-1002/F-104` delivered on 2026-12-19 and store date 2026-12-21, when checked for `expired`, then the day-2 request is refused.
- **R11-c:** Given electronics `QB-1003/E-401` delivered on 2026-12-14 and store date 2026-12-21, when checked for `damaged`, then day 7 is eligible; given a valid non-fresh item delivered on 2026-12-13, then day 8 is refused.
- **R12-a:** Given `QB-1001/F-102` with quantity 2 and unit price 260, when its refund is checked, then its amount is `520` and excludes the order's delivery fee.
- **R13-a:** Given an eligible `QB-1001/F-102` line, when a refund succeeds and the same line is checked or issued again, then the later attempt is refused with amount `0`.
- **R13-b:** Given only a prior eligibility check and no issued refund, when the line is checked again, then it remains eligible.
- **R14-a:** Given a previously eligible line that becomes invalid before issue time, when a refund is issued, then all rules are rechecked and the attempt fails without adding a refund record.
- **R14-b:** Given a refused attempt followed by a valid attempt, when the valid refund succeeds, then its ID is `RF-0001`; the next successful refund in that store is `RF-0002`.
- **R15-a:** Given summaries of 1 and 200 characters and a valid category/priority, when a ticket is created, then it succeeds; summaries of 0 or 201 characters fail.
- **R15-b:** Given an optional valid existing order ID in a supported input form, when a ticket is created, then its canonical ID is stored; an invalid or unknown order ID is rejected.
- **R16-a:** Given each listed category and priority, when used for ticket creation, then it is accepted; unsupported values are rejected.
- **R17-a:** Given two valid tickets created in one store, when listed, then their IDs are `T-0001` and `T-0002` and each record has exactly the required fields.
- **R18-a:** Given two new stores, when each is listed, then both start empty; when one receives a ticket or refund, then the other remains unchanged and its own first ID remains `T-0001` or `RF-0001`.
- **TC-01-a:** Given the constructor date is omitted and the configured store date is 2026-12-21, when a date-bound refund is checked, then eligibility uses 2026-12-21.

## 5. Edge cases

- Leading/trailing whitespace around an order ID does not change a supported ID; extra or missing digits are invalid.
- A phone number in an order field uses the partial-mask format from R3; phone numbers in delivery-note text use `[PHONE]`.
- An unknown order never produces order details or a refund eligibility result.
- Empty, whitespace-only, and non-matching product queries return an empty list.
- Refund checks and issue attempts reject undelivered orders, missing SKUs, invalid reasons, category/reason mismatches, out-of-window dates, and already-refunded lines with amount `0`.
- A failed refund does not mutate the refund list or advance its identifier sequence.
- Missing/invalid optional ticket order IDs, invalid categories/priorities, and out-of-range summary lengths fail without creating a ticket or advancing the ticket sequence.
- Refunds and tickets are in-memory only; new store instances do not load another instance's records.

## 6. Not included

- AI prompts, agent tools, model calls, or network access.
- Staff approval workflow, persistent refund/ticket storage, actual payment processing, or delivery-fee refunds.
- Changes to the supplied order/product/policy data or to the technical contract.
- Logging, CLI, API, frontend, triage, guardrails, or RAG.

## 7. Questions and client answers

| Question | Client's answer |
|---|---|
| Are any R1-R18 business rules unresolved? | No. `CLIENT-BRIEF.md` and `TECH-REQUIREMENTS.md` are authoritative. |

## 8. Change log

- v1 (2026-12-26): first version, checked against R1-R18 and the technical contract.
