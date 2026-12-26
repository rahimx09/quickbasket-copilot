# Phase 5 — Ticket triage

**Status:** Checked
**Branch:** `bonus/triage`
**Roadmap phase:** 5
**Requirements:** R16, R19–R23, G7, G11

## 1. Problem

Support staff need each customer message classified into a consistent ticket
shape before handling it. The classification must identify urgent safety and
public/legal complaints reliably, preserve any order ID in the message, and
provide a short summary without exposing personal data.

## 2. Scope

### In scope

- Add a standalone `triage` CLI command that accepts one customer message and
  prints one structured result.
- Return exactly these fields:
  - `category`: `order_status`, `refund`, `delivery_problem`,
    `product_question`, `complaint`, or `other`.
  - `priority`: `low`, `normal`, `high`, or `urgent`.
  - `language`: `english`, `urdu`, `roman_urdu`, or `mixed`.
  - `order_id`: a canonical QuickBasket order ID or `null`.
  - `summary`: one line, no longer than 120 characters.
  - `needs_human`: a boolean.
- Apply deterministic message-grounded order-ID and priority rules after
  classification.
- Preserve project privacy protections: mask personal data before sending the
  message to the model and in the returned summary.
- Include triage category accuracy in the existing evaluation report.

### Out of scope

- Changing the existing `chat` or `logs` command behavior.
- Creating or updating tickets in an external support system.
- Changing the existing chat agent's tools, policies, or guardrails.
- Adding RAG or a knowledge base; those remain future roadmap work.

## 3. Business rules

| ID | Requirement |
| --- | --- |
| R19 | Classify a message into the six-field result above. Categories and priorities use only the listed values. Language uses only the four listed values. |
| R20 | Return order IDs in canonical `QB-1001` form. If the message contains a valid ID, use the first valid ID mentioned, even if the model omitted or misread it. If the message has none, retain a valid normalized model result or return `null`. |
| R21 | A case-insensitive whole-word match for any of `fire`, `smoke`, `spark`, `sparks`, `shock`, `burn`, `burnt`, `poison`, `poisoning`, `vomit`, `vomiting`, `sick`, `hospital`, `aag`, `dhuan`, `dhuaan`, `bimar`, `bimaar`, or `ulti` forces `urgent` and `needs_human=true`. Substrings such as `shocked` do not count as the whole word `shock`. |
| R22 | A case-insensitive whole-word/phrase match for `lawyer`, `wakeel`, `court`, `police`, `legal`, `viral`, `social media`, `facebook`, or `tiktok` forces `needs_human=true` and priority of at least `high`. It must not lower `urgent`. |
| R23 | Normalize the summary to one line and limit it to 120 characters. |
| G7 | Do not send unmasked personal data to the model or return it in the summary. |
| G11 | Add category scoring to the existing support evaluation; the configured model must correctly classify at least 9 of the 12 support cases. |

## 4. User-visible behavior

Running `quickbasket triage "<message>"` produces a JSON object containing only
the six triage fields. Existing `chat` and `logs` commands retain their current
behavior. Invalid structured model output or configuration errors are reported
explicitly; they are not converted into a successful-looking default result.

## 5. Acceptance criteria

- [ ] A normal message returns all six fields with allowed category, priority,
  and language values.
- [ ] The result has no extra fields and `order_id` is canonical or `null`.
- [ ] A valid ID in the message takes precedence over a missing or incorrect
  model ID; the first ID is selected when there are multiple.
- [ ] Each R21 term is matched case-insensitively as a whole word; a substring
  such as `shocked` does not trigger the `shock` rule.
- [ ] Each R22 term/phrase requires human handling and raises priority to at
  least `high`, without lowering `urgent`.
- [ ] A summary containing newlines is reduced to one line and a summary longer
  than 120 characters is capped at 120.
- [ ] Personal data is masked before the model call and in the returned
  summary.
- [ ] The evaluation report records triage category results and reaches at
  least 9/12 on the configured-model support evaluation.
- [ ] Existing CLI behavior, guardrails, and tests remain unchanged.

## 6. Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Substring matching causes false safety escalations | Use whole-word matching and test both exact terms and near-misses such as `shocked`. |
| The model omits or corrupts an order ID | Extract supported IDs from the original message and canonicalize them with the existing order-ID normalizer. |
| A legal/public concern lowers an existing urgent priority | Apply monotonic priority escalation; legal/public matching only raises low/normal to high. |
| PII is repeated in a generated summary | Mask the model input and mask the returned summary. |
| Triage changes existing evaluation behavior | Add triage scoring while retaining existing support-tool and attack scoring. |

## 7. Questions and client answers

| Question | Answer |
| --- | --- |
| When a message contains multiple valid order IDs, which should be returned? | Use the first valid ID mentioned. |
