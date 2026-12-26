# Tasks: Support agent and logs

- Plan: `specs/02-agent-logs/plan.md`

> Each task is bounded. Write focused fake-model tests first; tick [x] only after its check passes.

- [x] 1 (R24-R25, R29, G5): Add failing tests for exact tool names/inputs, store delegation, model injection, policy prompt, and the required system instruction. | Files: `tests/test_agent.py` | Done when: all five tool contracts and prompt requirements are asserted offline.
- [x] 2 (R26-R27): Add failing tests for same-thread memory, different-thread isolation, `new`/`exit`, progress display, and final-only output. | Files: `tests/test_agent.py` | Done when: test messages show no cross-thread history or partial model text.
- [x] 3 (R28, L5): Add failing tool-error tests for a raising store method, sanitized model-visible error, apology/ticket offer, recovery, and error/tool log events. | Files: `tests/test_agent.py` | Done when: the agent finishes without exposing the raw exception.
- [x] 4 (G8, L6): Add failing approval tests for pause-before-issue, amount display, approved resume, rejected resume, required reasons, and no refund on rejection. | Files: `tests/test_agent.py` | Done when: only approval can invoke the store issue operation.
- [x] 5 (L1-L4): Add failing JSONL, schema/level, nested PII, provider-key omission, and text-boundary tests. | Files: `tests/test_logs.py` | Done when: output is one valid redacted event per line with exact limits.
- [x] 6 (L5-L7): Add failing tool-event and summary fixture tests, including missing-file zero counts and malformed-file errors. | Files: `tests/test_logs.py` | Done when: all eight counters match the contract and exact keys.
- [x] 7 (L8): Add failing CLI tests for summary and recent-event display. | Files: `tests/test_logs.py` | Done when: `--last N` shows at most N readable records.
- [x] 8 (R24, L1-L7): Implement `copilot/logs.py` and verify focused log tests. | Files: `copilot/logs.py`, `tests/test_logs.py` | Done when: redaction, event writes, summaries, and missing/malformed-file behavior pass.
- [x] 9 (R24-R29, G5, G8): Implement `copilot/agent.py` with five tools, injected model/store, policy/security prompt, thread checkpointer, safe tool-error handling, approval interrupt, and tool logs. | Files: `copilot/agent.py`, `tests/test_agent.py` | Done when: all agent tests pass and unapproved refunds cannot execute.
- [x] 10 (R26-R28, L1-L8): Implement `copilot/cli.py` chat and logs commands with thread lifecycle, progress-only updates, approval/resume, and final-only replies. | Files: `copilot/cli.py`, `tests/test_agent.py`, `tests/test_logs.py` | Done when: CLI tests pass for chat, approval, recovery, summary, and recent events.
- [x] 11 (R24-R29, L1-L8, G5, G8): Run `uv run pytest`, inspect JSONL output and the complete branch diff, confirm `.env` and supplied data are unchanged/uncommitted, and update this checklist. | Files: implementation and test files, `specs/02-agent-logs/tasks.md` | Done when: all tests pass and the branch contains only Phase 3 scope. Verification: 136 tests passed; Pylance workspace diagnostics empty; CLI `logs` and `logs --last 20` smoke tests passed; `.env`, supplied data, and runtime logs are not in the branch diff.
