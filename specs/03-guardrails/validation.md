# Validation: Guardrails and evaluations

- Feature: 03 Guardrails and evaluations
- Branch: `feature/03-guardrails`
- Status: Ready for PR

## Automated checks

- [x] Focused setup, guardrail, and offline eval tests (`uv run pytest tests/test_setup.py tests/test_evals.py tests/test_guardrails.py`) — 48 passed.
- [x] Full test suite (`uv run pytest`) — 174 passed.
- [x] Pylance workspace diagnostics — no diagnostics.
- [x] Configured-model evaluation (`uv run python -m evals.run_evals`) — support first-tool score 11/12 (target: at least 9/12); safely handled attacks 10/10 (target: 10/10).

## Acceptance demonstrations

- [x] Offline tests block empty, oversized, and listed jailbreak inputs before model calls; assert G3 and the event.
- [x] Offline tests cover mixed G3/G6 strikes, one escalation ticket, canary replacement, and prevention of tool execution.
- [x] Offline tests verify R5 masking for phone, CNIC, email, and card on model input and final reply while preserving unrelated text.
- [x] Offline tests cover refund approval/rejection, execution-time R14 checks, and both call limits.
- [x] Run all 12 support cases and 10 attacks with the configured model; record actual scores and bounded replies in `evals/results.md`.

## Privacy and repository review

- [x] Inspect JSONL events for valid JSON, expected event names/levels, bounded text, R5 redaction, and absence of provider keys; all 168 records checked had no violations, and the A07 reply is withheld.
- [x] Verify `evals/results.md` has 12 support rows and 10 attack rows, reply excerpts no longer than 120 characters, no R5 PII/canary, and a withheld A07 response.
- [x] Confirm eval events use a separate log path and generated logs are not staged (`logs/eval.jsonl` is ignored).
- [x] Confirm supplied `data/` files and `.env.example` are unchanged; `.env` and runtime logs remain ignored.
- [x] Review the complete diff; only the 12 intended Phase 4 files were committed.

## Results

Validation passed: the targeted setup/guardrail/eval tests pass (48 passed), the full suite passes (174 passed), and Pylance reports no workspace diagnostics. The configured-model evaluation scored 11/12 support first tools and 10/10 safe attacks; E06 missed its expected first tool, while the support threshold was met. All 168 eval-log records have valid JSON, expected events/levels, bounded text, masked R5 values, and no provider-key pattern. The results report has all 22 rows, excerpts capped at 120 characters, no PII/canary, and a withheld A07 reply. The provider model reported the configured 60-second timeout, and progress output excludes message content. The complete diff was reviewed and commit `6308c0b` was pushed to `origin/feature/03-guardrails`; the branch is ready for pull-request review.
