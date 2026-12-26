# Phase 5 — Ticket triage tasks

**Branch:** `bonus/triage`

| ID | Task | Depends on | Status |
| --- | --- | --- | --- |
| T0 | Check and commit the Phase 5 specification | — | Done |
| T1 | Add offline contract and rule tests | T0 | Done |
| T2 | Implement the structured triage service and deterministic rules | T1 | Done |
| T3 | Add the standalone triage CLI command | T2 | Done |
| T4 | Add triage scoring to the evaluation runner and report | T2 | Done |
| T5 | Run targeted tests, full tests, diagnostics, and configured-model evaluation | T3, T4 | Done (provider timeout noted) |
| T6 | Record validation evidence, commit implementation, and push the branch | T5 | Done |
| T7 | Pause for the user to open/merge the PR and delete the remote branch | T6 | Waiting for user |

## Task details

- **T0:** Review the spec against R16, R19–R23, G7, G11, and the Phase 5
  technical contract; commit documentation before code changes.
- **T1:** Cover the six-field result, injected structured model call, PII,
  first-mentioned order ID, each escalation term, substring near-misses,
  priority non-downgrade, summary constraints, CLI shape, and eval scoring.
- **T2:** Implement `TicketTriage`, `apply_priority_rules`, and
  `triage_message` in `copilot/triage.py`.
- **T3:** Add only the `triage` command; preserve `chat` and `logs`.
- **T4:** Score accepted category labels on all support cases and preserve the
  existing tool and attack evaluation measures.
- **T5:** Run focused tests first, then full pytest, diagnostics, CLI smoke
  checks, and the configured-model eval.
- **T6:** Update validation evidence, commit all Phase 5 implementation
  changes, and push `bonus/triage`.
- **T7:** Stop at the established PR gate; do not merge the PR or advance to a
  later phase on the user's behalf.
