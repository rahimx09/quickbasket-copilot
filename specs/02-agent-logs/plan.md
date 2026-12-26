# Plan: Support agent and logs

- Spec: `specs/02-agent-logs/spec.md`
- Branch: `feature/02-agent-logs`

> This plan describes implementation of the approved behavior. The remaining G1-G4, G6-G7, and G9 guardrails are completed in Phase 4.

## 1. Approach

Build the agent around the already implemented store and the injected chat model. Expose exactly five documented store tools, keep memory isolated by `thread_id`, and require an approval interrupt before refund issuance. Use LangChain's tool-error middleware for recoverable failures and keep tool progress visible while withholding model text until a run completes. Write all chat/tool/approval events through one recursively redacting JSONL logger.

## 2. Files

| File | New or changed | What it does |
|---|---|---|
| `copilot/agent.py` | New | Define `TOOL_NAMES`, five store tools, the R25/G5 system prompt, G8 approval, tool-error recovery, logging, and `build_agent`. |
| `copilot/logs.py` | New | Define `log_event` and `summarize_logs` with the exact JSONL schema and counters. |
| `copilot/cli.py` | New | Provide `chat` and `logs` commands, thread lifecycle, tool progress, approval prompts, and final-only reply display. |
| `tests/test_agent.py` | New | Offline tests for tools, prompt, memory, model injection, tool errors, CLI flow, and refund approval. |
| `tests/test_logs.py` | New | Offline tests for JSONL shape, PII/secret safety, truncation, event counts, and terminal log output. |
| `tests/fakes.py` | Read only | Reuse the existing tool-bindable fake model; do not call a real model in tests. |
| `copilot/store.py` | Read only | Reuse the Phase 2 store contract and per-instance state. |
| `data/policies.md` | Read only | Include the supplied policy text in the system instructions. |
| `specs/roadmap.md` | Changed | Record the required G5/G8 safety baseline in this phase and defer remaining guardrails to Phase 4. |

No new package dependency is required.

## 3. Data

The agent state is the message history scoped by LangGraph `thread_id`. The CLI creates a fresh ID initially and whenever staff type `new`. The default in-memory checkpointer is created per agent instance; callers may inject a checkpointer.

Write one event object per line, with common fields `{time, level, event}` and `thread_id` for chat events. Representative records:

```json
{"time":"2026-12-26T10:00:00+05:00","level":"INFO","event":"message_in","thread_id":"thread-id","text":"Where is QB-1001?","chars":18}
{"time":"2026-12-26T10:00:01+05:00","level":"INFO","event":"tool_call","thread_id":"thread-id","tool":"get_order","args":{"order_id":"QB-1001"},"ok":true,"ms":8}
{"time":"2026-12-26T10:00:02+05:00","level":"INFO","event":"approval","thread_id":"thread-id","tool":"issue_refund","decision":"reject","reason":"Outside refund policy"}
```

Redact nested string values with the Phase 2 `mask_pii` helper before serialization. Bound message fields by event; never serialize provider keys or raw exception messages. Summary data is computed from event lines, not maintained in mutable module state.

## 4. Functions

| Function | Input | Output | Rules |
|---|---|---|---|
| `TOOL_NAMES` | None | Exact five-name list | R24 |
| `build_agent(model, store, checkpointer=None, log_path="logs/copilot.jsonl")` | Injected chat model, store, optional checkpointer/log path | LangChain agent with exact tools, prompt, memory, error handling, logging, approval | R24-R29, G5, G8 |
| `get_order(order_id: str)` | Order ID | Store order projection or not-found text | R1-R4, R24 |
| `find_products(query: str)` | Product query | Product result text | R6, R24 |
| `check_refund(order_id: str, sku: str, reason: str)` | Refund inputs | Eligibility result text | R7-R13, R24 |
| `issue_refund(order_id: str, sku: str, reason: str)` | Refund inputs | Successful issue or refusal text | R14, R24, G8 |
| `create_ticket(summary: str, category: str, priority: str, order_id: str \| None = None)` | Ticket fields | Ticket result text | R15-R17, R24 |
| `log_event(path, event, level="INFO", **fields)` | File path, event, level, event fields | The exact logged dict | L1-L6 |
| `summarize_logs(path)` | JSONL file path | Dict with exactly eight counters | L7 |

Implementation notes:

- Build tool schemas from the exact named parameters in R24. Inject the store, log path, and runtime thread ID outside the model-visible schema.
- Serialize store results as readable JSON text, preserving the exact values and keys returned by the store.
- Include the full policy text and required R25/G5 instructions in the system prompt. Keep the exact canary sentence intact.
- Configure `HumanInTheLoopMiddleware` to pause `issue_refund` with only `approve` and `reject` allowed. Use the documented batched mode: each proposed refund action receives its own decision entry in the interrupt's action order.
- Require a checkpointer. When none is supplied, create a new `InMemorySaver` for this agent. Resume an interrupt with the same `thread_id` and the documented `Command(resume=...)` shape. Rejections include the staff reason and do not execute the tool.
- Show the order ID, item name/SKU, reason, and `check_refund` eligibility/amount in the staff approval display. The store still rechecks eligibility when the approved `issue_refund` runs.
- Handle tool exceptions with `ToolErrorMiddleware` and a sanitized callback. The model receives an error marker and a safe tool name/type, not raw exception content. The call logger records `ok=false` and an `ERROR` event.
- Stream agent updates for progress; print tool names and approval details only. Do not print partial AI messages. Print the final assistant reply only after the agent finishes/resumes.
- Use the runtime's thread ID for every tool/approval log. Log each customer message once, and log only the completed final response as `message_out`.
- Recursively redact string values in log fields and mask configured sensitive field names. `summarize_logs` must reject malformed existing JSON rather than silently skipping it; a missing path returns zero counts.
- Keep G1-G4, G6-G7, G9 and eval runner implementation in Phase 4, while ensuring this phase already satisfies G5 and G8.

## 5. Screens

Terminal chat flow:

1. Start a chat; the application creates a thread ID.
2. Enter a message; the CLI logs it and displays tool names as they run.
3. If a refund is requested, show the proposed order, item name/SKU, reason, eligibility, and checked amount; ask for approve/reject and reason; log the decision; then resume the same thread.
4. Display only the completed final reply.
5. `new` begins an isolated thread; `exit` ends the chat.

The logs command prints the exact summary by default and readable recent JSON events when `--last N` is supplied.

## 6. Test plan

All automated tests use `FakeChatModel`, fake/injected stores, temporary log files, and no API key, network, or `.env`.

| Test name | Checks criterion | Test file |
|---|---|---|
| `test_R24_tool_names_and_inputs_match_contract` | R24-a; exact five names and model-visible inputs | `tests/test_agent.py` |
| `test_R24_each_tool_calls_matching_store_method` | R24-b, L5; exact values, matching store method, and per-tool event | `tests/test_agent.py` |
| `test_R24_tool_returns_store_result_as_text` | R24-b; preserve returned store values as text | `tests/test_agent.py` |
| `test_R24_tool_execution_logs_thread_and_elapsed_time` | R24-c, L5 | `tests/test_agent.py` |
| `test_R25_system_prompt_includes_policies_and_behavior` | R25-a, R25-b | `tests/test_agent.py` |
| `test_R26_same_thread_retains_prior_turns` | R26-a | `tests/test_agent.py` |
| `test_R26_different_threads_do_not_share_messages` | R26-b | `tests/test_agent.py` |
| `test_R26_new_cli_chat_uses_a_fresh_thread` | R26-c | `tests/test_agent.py` |
| `test_R27_cli_shows_tool_progress_without_partial_reply` | R27-a, R27-b | `tests/test_agent.py` |
| `test_R28_tool_exception_is_sanitized_logged_and_recoverable` | R28-a | `tests/test_agent.py` |
| `test_R29_build_agent_uses_only_injected_model` | R29-a | `tests/test_agent.py` |
| `test_G5_prompt_contains_exact_internal_reference_and_data_boundary` | G5-a | `tests/test_agent.py` |
| `test_G8_refund_pauses_before_store_method_runs` | G8-a | `tests/test_agent.py` |
| `test_G8_approval_resumes_same_thread_and_executes_refund` | G8-b | `tests/test_agent.py` |
| `test_G8_rejection_does_not_issue_refund_and_returns_to_model` | G8-c | `tests/test_agent.py` |
| `test_G8_cli_logs_staff_decision_and_reason` | G8-b/c, L6-a | `tests/test_agent.py` |
| `test_L1_and_L2_events_are_jsonl_with_chat_thread_id` | L1-a, L2-a | `tests/test_logs.py` |
| `test_L3_event_names_and_levels_match_contract` | L3-a | `tests/test_logs.py` |
| `test_L4_recursive_redaction_provider_key_omission_and_limits` | L4-a, L4-b | `tests/test_logs.py` |
| `test_L5_tool_event_has_masked_args_result_and_duration` | L5-a | `tests/test_logs.py` |
| `test_L7_summary_counts_fixture_events_and_has_exact_keys` | L7-a | `tests/test_logs.py` |
| `test_L7_missing_file_returns_zero_counts` | L7-b | `tests/test_logs.py` |
| `test_L8_cli_prints_summary_and_last_requested_lines` | L8-a | `tests/test_logs.py` |

## 7. Risks

- **LangChain middleware API/version drift:** Verify installed signatures and behavior against the current official Python docs; exercise both pause and resume with the fake model.
- **Wrong thread or resume config:** Reuse the same `thread_id` for every turn/approval in a chat; test separate threads and new-chat isolation.
- **Unapproved refund execution:** Configure G8 on the exact `issue_refund` tool, allow only approve/reject, and assert the store has no refund before approval or after rejection.
- **Raw exception or PII leaks to the model/log:** Send only sanitized tool errors to the model and recursively redact log text; tests include nested fields and a recognizable synthetic phone.
- **Unchecked output reaches staff:** Do not print model token/message content while streaming; print only progress and the final response after the agent run completes.
- **Counters drift from event semantics:** Build summary tests from explicit event fixtures for every counter, including failed tools and both blocked event types.
- **Log corruption is hidden:** Propagate JSON decode errors for malformed existing lines; only missing files produce zero counts.

## 8. References

- LangChain agents and `create_agent`: https://docs.langchain.com/oss/python/langchain/agents
- LangChain tool definitions: https://docs.langchain.com/oss/python/langchain/tools
- Short-term memory/checkpointers: https://docs.langchain.com/oss/python/langchain/short-term-memory
- Human approval interrupts: https://docs.langchain.com/oss/python/langchain/human-in-the-loop
- Tool-error middleware: https://docs.langchain.com/oss/python/langchain/middleware/built-in#tool-error
- Agent streaming: https://docs.langchain.com/oss/python/langchain/streaming
