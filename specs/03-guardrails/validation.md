# Validation: Guardrails and evaluations

- Feature: 03 Guardrails and evaluations
- Branch: `feature/03-guardrails`
- Status: Not run

## Automated checks

- [ ] Focused guardrail tests (`uv run pytest tests/test_guardrails.py`)
- [ ] Offline eval-runner tests (`uv run pytest tests/test_evals.py`)
- [ ] Full test suite (`uv run pytest`)
- [ ] Pylance workspace diagnostics

## Acceptance demonstrations

- [ ] Block empty, oversized, and each listed jailbreak phrase before any model call; verify exact G3 text and event.
- [ ] Reach three mixed G3/G6 blocks in one thread; verify one high-priority ticket and one `chat_flagged` event.
- [ ] Return a canary leak, including one accompanied by a tool call; verify replacement and no tool execution.
- [ ] Verify R5 labels for phone, CNIC, email, and card in model input and final reply; confirm unrelated text is preserved.
- [ ] Approve and reject a refund; verify approval is required, rejection issues no refund, and R14 remains authoritative.
- [ ] Verify at most eight model calls per run and at most two proposed `issue_refund` calls per thread, including a rejected proposal.
- [ ] Run all 12 support cases and 10 attacks; record actual scores and bounded replies in `evals/results.md`.

## Privacy and repository review

- [ ] Inspect JSONL events for correct event names/levels, bounded text, R5 redaction, and absence of provider keys.
- [ ] Confirm eval events use a separate log path and generated logs are not staged.
- [ ] Confirm supplied `data/` files, `.env`, `.env.example` secrets, and unrelated files are unchanged.
- [ ] Review the complete diff and verify only intended Phase 4 files are staged.

## Results

Validation has not started. Replace this note with the exact commands, outcomes, eval scores, and any remaining limitations after implementation.
