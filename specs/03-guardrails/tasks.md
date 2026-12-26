# Tasks: Guardrails and evaluations

- Plan: `specs/03-guardrails/plan.md`

> Write focused tests before implementation. Complete the documentation-only commit before beginning these code tasks.

- [x] 1 (G1/G2): Add offline tests for empty, length boundaries, phrase list, case/whitespace variants, and reason precedence. | Files: `tests/test_guardrails.py` | Done when: tests fail for the missing `check_input` contract.
- [x] 2 (G1/G2): Implement `check_input(text)` without changing `mask_pii(text)`. | Files: `copilot/safety.py` | Done when: focused G1/G2 tests pass.
- [x] 3 (G3/G4): Add tests for blocked-input short-circuit, exact reply, strike persistence, and one-time escalation. | Files: `tests/test_guardrails.py` | Done when: tests prove the model is not called for blocked input.
- [x] 4 (G6): Add tests for canary replacement, logging, and preventing proposed tool execution. | Files: `tests/test_guardrails.py` | Done when: fake model output cannot leak the canary or execute a tool.
- [x] 5 (G7): Add tests for all R5 values on input/output and exact labels/order-ID preservation. | Files: `tests/test_guardrails.py` | Done when: model input and final state contain only R5 labels.
- [x] 6 (G8/G10): Add approval/rejection and execution-time store-rule regression tests. | Files: `tests/test_guardrails.py` | Done when: rejection produces no refund and approval cannot bypass R14.
- [x] 7 (G9): Add tests for the eight-call run cap, reset after approval resume, and two proposed refunds including rejected proposals. | Files: `tests/test_guardrails.py` | Done when: the ninth model call and third refund proposal are prevented politely.
- [x] 8 (G1-G9): Implement typed guardrail state and middleware, custom PII detection/normalization, built-in call-limit middleware, and polite final limit responses in the documented registration/execution order. Preserve existing G5/G8 middleware and five tools. | Files: `copilot/agent.py` | Done when: middleware integration tests pass and checked replies are the only final outputs.
- [x] 9 (G11/G12): Add offline runner tests for isolated stores/threads, captured first tool, actual input-block status, automatic approval rejection, safety criteria, and report shape. | Files: `tests/test_evals.py` | Done when: tests run only with `FakeChatModel`.
- [x] 10 (G11/G12): Implement the real-model support and attack evaluator, separate eval logs, and bounded Markdown results. | Files: `evals/run_evals.py`, `evals/results.md` | Done when: a test run writes the required format and rejects all pending refund approvals.
- [x] 11 (G1-G12): Run the full offline suite and required configured-model evals; investigate any unmet target without relaxing controls. | Files: `specs/03-guardrails/validation.md`, `evals/results.md` | Done when: tests pass, eval targets are measured, and actual results are recorded.
- [x] 12 (G1-G12): Review the complete branch diff, confirm no keys/PII/runtime logs or supplied-data changes, and commit/push the completed phase. | Files: all Phase 4 files | Done when: the feature branch is pushed and ready for the user's pull-request review.
