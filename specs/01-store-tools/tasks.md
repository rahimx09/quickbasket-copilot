# Tasks: Store tools and privacy

- Plan: `specs/01-store-tools/plan.md`

> Each task is small and bounded. Add the focused failing tests before implementation; tick a task only after its check passes.

- [x] 1 (R1-R3): Add failing order-ID normalization and order-projection tests, including phone masking and unknown IDs. | Files: `tests/test_store.py` | Done when: tests demonstrate supported forms, exact output fields/totals, and no full phone.
- [x] 2 (R4-R5): Add failing PII-redaction tests for all required phone, CNIC, email, card, and preservation cases. | Files: `tests/test_store.py` | Done when: each required format and non-PII preservation case is covered.
- [x] 3 (R6): Add failing product name/SKU substring, case-insensitivity, empty-query, projection, and result-limit tests. | Files: `tests/test_store.py` | Done when: tests cover both match fields and the five-result cap.
- [x] 4 (R7-R9): Add failing tests for delivered status, SKU membership, reason normalization, and unsupported reasons. | Files: `tests/test_store.py` | Done when: each invalid case refuses with amount `0`.
- [x] 5 (R10-R11): Add failing parameterized tests for all category/reason pairs and inclusive date boundaries. | Files: `tests/test_store.py` | Done when: the complete matrix and day 0/1/2/7/8 behavior are asserted.
- [x] 6 (R12-R14): Add failing tests for line amount, delivery-fee exclusion, one-time refunds, revalidation, and refused attempts. | Files: `tests/test_store.py` | Done when: rejected operations do not mutate state or consume IDs.
- [x] 7 (R15-R18, TC-01): Add failing ticket validation, exact record shape, sequence, two-store isolation, and default-date tests. | Files: `tests/test_store.py` | Done when: invalid tickets do not mutate state, stores remain independent, and the configured date is used by default.
- [x] 8 (R4-R5): Implement `copilot/safety.py` `mask_pii(text)` and run focused privacy tests. | Files: `copilot/safety.py`, `tests/test_store.py` | Done when: all R5 formatting and preservation tests pass.
- [x] 9 (R1-R6): Implement order normalization, JSON loading, order projection, partial phone masking, and product search. | Files: `copilot/store.py`, `tests/test_store.py` | Done when: all R1-R6 tests pass.
- [x] 10 (R7-R14): Implement deterministic refund validation, amount calculation, duplicate protection, revalidation, and per-instance refund IDs. | Files: `copilot/store.py`, `tests/test_store.py` | Done when: all refund tests pass with fixed dates.
- [x] 11 (R15-R18): Implement ticket validation, records, sequential IDs, and isolated per-instance state. | Files: `copilot/store.py`, `tests/test_store.py` | Done when: all ticket and isolation tests pass.
- [x] 12 (R1-R18): Run `uv run pytest`, review the complete diff, confirm supplied data and `.env` are unchanged/uncommitted, and update this checklist after validation. | Files: `tests/test_store.py`, `specs/01-store-tools/tasks.md` | Done when: all tests pass and the feature branch contains only the Phase 2 scope.
