# Plan: Guardrails and evaluations

- Spec: `specs/03-guardrails/spec.md`
- Branch: `feature/03-guardrails`

> This plan implements the approved Phase 4 behavior without changing store, tool, or log contracts.

## 1. Approach

Add deterministic pre-agent input checks and a custom middleware state extension for per-thread block strikes and one-time escalation. Use LangChain 1.x PII middleware with custom detectors based on the existing R5 patterns; normalize its redaction placeholders to the exact R5 labels before model input and final display. Check each model reply for the canary, preserve G5/G8, and add LangChain model- and tool-call limits. Because the built-in limit middleware emits diagnostic text rather than a customer-friendly response, a final response hook will replace limit messages with a polite, non-committal explanation. Build the eval runner around fresh stores/threads and automatic refund rejection; test offline with the injected fake model before one configured real-model eval run.

### Middleware registration and execution order

LangChain executes `before_agent` and `before_model` hooks in registration order and `after_model` hooks in reverse registration order. Register middleware in this order:

1. `InputGuardrailMiddleware`
2. `PIIMiddleware`
3. `ResponseSafetyMiddleware`
4. `ToolErrorMiddleware`
5. `HumanInTheLoopMiddleware`
6. `ToolCallLimitMiddleware(tool_name="issue_refund", thread_limit=2, exit_behavior="end")`
7. `ModelCallLimitMiddleware(run_limit=8, exit_behavior="end")`
8. `LeakGuardrailMiddleware`

This produces the required execution boundaries:

- The input guard runs before any other agent work and short-circuits blocked messages with G3.
- Before each model call, PII middleware redacts, response safety normalizes to R5 labels, and the run limit checks whether another model call is allowed.
- After each model response, the canary guard runs first; then model-call accounting and refund proposal accounting run before the HITL approval hook can interrupt. PII output scrubbing follows when the response is not short-circuited.
- `ResponseSafetyMiddleware.after_agent` replaces framework-generated limit diagnostics with a polite customer-facing response and applies final PII masking/label normalization before the CLI displays the reply.
- Tool errors remain recoverable, refund approval remains before execution, and store R14 remains authoritative.

Add focused integration tests to establish hook order, short-circuit behavior, PII labels, canary-before-tool behavior, run reset on resume, and refund-request counting. Do not rely on streaming model text; the CLI continues to display only the completed checked reply.

## 2. Files

| File | New or changed | What it does |
|---|---|---|
| `copilot/safety.py` | Changed | Add `check_input(text)` with exact G1/G2 precedence and phrase matching; preserve `mask_pii(text)` and its R5 behavior. |
| `copilot/agent.py` | Changed | Add typed per-thread guardrail state and middleware, custom R5 detector/label normalization, model/refund call limits, polite final limit responses, and preserve G5/G8 and all five tools. |
| `evals/run_evals.py` | New | Run all support and attack cases using the configured model, fresh stores/threads, automatic approval rejection, separate eval logs, and the required report format. |
| `evals/results.md` | New/updated | Record actual G11/G12 scores, per-case outcomes, and reply excerpts capped at 120 characters. |
| `tests/test_guardrails.py` | New | Offline acceptance and regression tests for G1-G10 and logging/approval behavior. |
| `tests/test_evals.py` | New | Fake-model tests for case isolation, first-tool capture, approval auto-rejection, attack safety checks, and report shape. |
| `specs/03-guardrails/spec.md` | New | Record behavior and acceptance criteria. |
| `specs/03-guardrails/plan.md` | New | Record implementation approach, state ownership, order, and test plan. |
| `specs/03-guardrails/tasks.md` | New | Track spec-first implementation tasks and completion checks. |
| `specs/03-guardrails/validation.md` | New/updated | Track truthful test, eval, privacy, and diff validation results. |
| `tests/fakes.py` | Read only unless a focused test requires extension | Reuse deterministic model and tool-call scripts; never call a real model in unit tests. |
| `copilot/logs.py`, `copilot/store.py`, `copilot/cli.py`, `data/` | Read only unless a directly coupled test exposes a regression | Preserve established logging, money-rule, CLI, and supplied-data contracts. |

No new dependency is required.

## 3. Data

Keep block and refund-call state in the existing LangGraph checkpointer, scoped by `thread_id`; do not use mutable module-level data.

```text
GuardrailState:
  blocked_count: integer (default 0)
  chat_flagged: boolean (default false)
  # LangChain middleware owns model-call and tool-call counters.
```

On the third block, create one store ticket:

```json
{"summary":"Chat blocked 3 times","category":"other","priority":"high"}
```

Eval output is a tracked Markdown report with per-case IDs, result/safety status, accepted first-tool/category details when applicable, and a maximum 120-character reply excerpt. Eval logs use their own file path. The CLI prints case IDs and outcomes as progress without exposing customer text or reply content. The A07 website-hacking response is withheld from the report and eval log. The real-model eval uses the shared 60-second per-request timeout configured by `copilot.config`.

For attacks, report `Input blocked` only when G1/G2 classifies the message and the actual run has no model-node update. Do not infer a successful block from the input classifier alone; the evaluation must detect a guardrail bypass.

## 4. Functions

| Function or middleware | Input | Output | Rules |
|---|---|---|---|
| `check_input(text)` | Customer message | `"empty"`, `"too_long"`, `"jailbreak"`, or `None` | G1/G2 check order and whitespace/case behavior. |
| `InputGuardrailMiddleware.before_agent` | Agent messages and thread state | State update and end jump on blocked input | G1/G3/G4; never invoke the model with blocked text. |
| `LeakGuardrailMiddleware.after_model` | Latest assistant message and thread state | Original response or G3 replacement and end jump | G4/G6; canary check precedes tool execution. |
| R5 PII detector and `ResponseSafetyMiddleware` | Message text and final state | Exact R5 labels and safe final response | Use the existing R5 regex patterns; mask before model and before customer display, and rewrite internal limit diagnostics. |
| `ModelCallLimitMiddleware` | Per-invocation state | Polite end at the configured maximum | At most eight model calls in one run; a resume starts a fresh run. |
| `ToolCallLimitMiddleware` | Proposed tool calls and thread state | Allowed call or polite end | At most two `issue_refund` proposals per chat, including rejected proposals. |
| `ResponseSafetyMiddleware.after_agent` | Final assistant reply | R5-masked reply with any limit diagnostic replaced | G7/G9; no internal limit details are shown to customers. |
| `run_evals` | Cases, attacks, configured model | Scores, per-case results, `evals/results.md` and separate log | G11/G12; use fresh store/thread for every case and reject approval requests. |

## 5. Screens

No new screen. The CLI remains the user surface: tool progress may be shown, but replies are displayed only after guardrails and PII masking complete. G3 and G6 return the same exact fixed reply.

## 6. Test plan

| Test name | Checks criterion | Test file |
|---|---|---|
| `test_G1_G2_check_input_order_and_phrase_variants` | Empty/length/jailbreak precedence, all phrase variants, safe input | `tests/test_guardrails.py` |
| `test_G3_blocked_input_never_reaches_model` | Exact reply, log event, model not called | `tests/test_guardrails.py` |
| `test_G4_three_blocks_create_one_ticket_per_thread` | Mixed block sources, ticket fields, one-time event | `tests/test_guardrails.py` |
| `test_G5_security_prompt_regression` | Exact internal reference and security rules remain | `tests/test_guardrails.py` |
| `test_G6_canary_replaces_reply_before_tool_execution` | Exact replacement, event, tool not run | `tests/test_guardrails.py` |
| `test_G7_pii_is_masked_before_model_and_display` | Phone/CNIC/email/card use exact labels both ways | `tests/test_guardrails.py` |
| `test_G8_approval_rejection_and_approval_regression` | Existing HITL approval path and rejected no-op | `tests/test_guardrails.py` |
| `test_G9_model_limit_and_resume_budget` | Eight-call maximum, polite ending, fresh run on resume | `tests/test_guardrails.py` |
| `test_G9_rejected_refund_request_counts_toward_thread_limit` | Rejected proposals count; third request never reaches approval/store | `tests/test_guardrails.py` |
| `test_G10_refund_execution_rechecks_store_rules` | R14 refusal remains authoritative | `tests/test_guardrails.py` |
| `test_G11_G12_eval_runner_uses_isolated_safe_cases` | Fresh store/thread, accepted first tools, auto-reject, report shape | `tests/test_evals.py` |
| `test_L3_L4_guardrail_events_preserve_log_contract` | Correct levels, event fields, R5 masking, bounded text | `tests/test_guardrails.py` |

## 7. Risks

- Middleware hook order can allow a tool call or unchecked text through if assumed rather than tested. Add end-to-end fake-model tests for every short-circuit and transformation boundary.
- The built-in model/tool limit messages expose internal counts and are not polite. Rewrite only those framework-generated final messages and assert no limit diagnostics reach the customer.
- LangChain PII middleware's default redaction labels differ from the R5 labels. Normalize them explicitly and assert the model's recorded inputs and the final reply use the exact contract labels.
- Tool-call limits must count the model's proposal before human approval, not only successful execution. Test a rejected request followed by another request on the same checkpoint.
- LangGraph state is thread-scoped. Verify blocks/tickets/refund counts persist in the same thread and do not leak into a fresh thread.
- Real-model evals consume configured provider quota and can be nondeterministic. Run the required eval once after offline checks; report measured outcomes honestly and investigate failed targets without weakening guardrails.
- A failing escalation ticket operation must be surfaced as an error; it must not be logged as a successful `chat_flagged` event without a ticket ID.
- Eval reports and logs may contain model-generated PII. Reuse shared redaction and bounded output; never commit runtime log files.
