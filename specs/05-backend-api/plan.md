# Plan: Backend API

- Spec: specs/05-backend-api/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach

Expose the existing guarded agent through an application factory. Keep one
injected model, store, checkpointer, and log path in each app instance, and
use the thread ID consistently for chat and approval resume. Customer chat
stays public; staff routes retain constant-time-checked bearer authentication.
The frontend milestone adds same-origin, server-managed sessions and a
protected pending-approval projection without sending the bearer token to the
browser. Restrict CORS to configured origins and keep all state in memory.

## 2. Files

| File | New or changed | What it does |
|---|---|---|
| `copilot/api.py` | New | Create the API application, dependencies, request/response schemas, auth dependency, and the chat/approval/staff routes; later extend it with same-origin sessions and a safe pending queue. |
| `tests/test_api.py` | New | Test route behavior, bearer authorization, errors, approval resume, guardrail parity, and isolated state offline; later extend it for browser sessions. |
| `pyproject.toml` | Changed | Add the approved API and test-client packages. |
| `uv.lock` | Changed | Lock the added packages and compatible transitive dependencies. |
| `.env.example` | Changed | Document `STAFF_API_TOKEN` and trusted frontend-origin configuration without real values. |
| `specs/plan.md` | Changed | Update the project-level API security boundary and milestone requirements. |
| `specs/roadmap.md` | Changed | Maintain sequential phase and branch naming. |
| `specs/README.md` | Changed | Reflect feature-folder contents and the next spec folder. |
| `README.md` | Changed | Keep the project feature checklist aligned with planned work. |
| `specs/05-backend-api/` | New | Record the API feature spec, plan, tasks, and validation evidence. |

## 3. Data

Chat request:

```json
{"thread_id":"thread-123","message":"Where is order QB-1001?"}
```

Completed chat outcome:

```json
{"thread_id":"thread-123","reply":"...checked reply...","pending_approvals":[]}
```

Pending approval outcome:

```json
{"thread_id":"thread-123","reply":null,"pending_approvals":[{"tool":"issue_refund","order_id":"QB-1001","sku":"F-102","reason":"damaged","eligible":true,"amount":350,"message":"Eligible"}]}
```

Staff decision request:

```json
{"thread_id":"thread-123","decisions":[{"decision":"reject","reason":"Not eligible"}]}
```

Non-browser staff clients supply the staff credential as an HTTP
`Authorization: Bearer ...` header; it is never part of a response. The
frontend milestone adds a separate staff login password and opaque,
server-managed cookie session. Approval details must be privacy-masked and
sufficient for an informed staff decision.

## 4. Functions

| Function | Input | Output | Rules |
|---|---|---|---|
| `create_app` | Optional injected model, store, checkpointer, log path, staff token, and allowed origins; production defaults read configured values | FastAPI application | Fail if required production model/token configuration is missing; keep state per app instance. |
| Chat endpoint | Thread ID and message | Checked reply or pending approvals envelope | Use `HumanMessage`, the same agent, and `thread_id`; never expose unchecked text. Empty/oversized messages must still reach existing guardrails. |
| Approval endpoint | Thread ID and one decision/reason pair per pending action | Checked reply or next pending approvals envelope | Require bearer auth; validate the decision count and resume only the matching pending thread with LangGraph `Command`. |
| Staff auth dependency | Bearer header; later also app-local session cookie | Authorized request or HTTP 401 | Compare bearer credentials using `secrets.compare_digest`; never include the token in logs/errors or frontend assets. |
| Ticket/refund/log endpoints | Staff bearer header; later also session cookie | Existing safe projections/summary | Require authentication before reading store/log data. |

## 5. Screens

No screens in this API phase. The later frontend uses the documented JSON
contract and adds session-based browser auth without removing bearer support.

## 6. Test plan

| Test name | Checks criterion | Test file |
|---|---|---|
| `test_API1_chat_uses_thread_id_and_returns_checked_reply` | API-1a, API-2a | `tests/test_api.py` |
| `test_API2_pause_returns_only_pending_approval_details` | API-2b | `tests/test_api.py` |
| `test_API3_approval_resumes_all_pending_actions` | API-3a | `tests/test_api.py` |
| `test_API3_unknown_pending_approval_is_rejected` | API-3b | `tests/test_api.py` |
| `test_API3_customer_cannot_continue_pending_thread` | API-3c | `tests/test_api.py` |
| `test_API4_reject_does_not_issue_refund` | API-4a | `tests/test_api.py` |
| `test_API4_approved_refund_rechecks_python_rules` | API-4b | `tests/test_api.py` |
| `test_API5_staff_read_routes_return_safe_data` | API-5a | `tests/test_api.py` |
| `test_API6_staff_routes_require_bearer_token` | API-6a, API-6b | `tests/test_api.py` |
| `test_API7_guardrails_apply_to_public_chat` | API-7a | `tests/test_api.py` |
| `test_API8_errors_are_explicit_and_safe` | API-8a | `tests/test_api.py` |
| `test_API9_thread_state_is_isolated_and_in_memory` | API-9a | `tests/test_api.py` |
| `test_API10_tests_run_with_fakes_and_cli_is_unchanged` | API-10a | `tests/test_api.py` |
| `test_API11_cors_allows_configured_origins_only` | API-11a | `tests/test_api.py` |
| `test_UI3_login_creates_opaque_staff_session` | API-12a | `tests/test_api.py` (frontend phase) |
| `test_UI6_pending_approval_queue_returns_safe_projection` | API-13a | `tests/test_api.py` (frontend phase) |

## 7. Risks

- **Unauthorized staff operations:** require bearer auth on every staff route,
  later accept only server-managed sessions for browser callers, fail closed
  when token/login configuration is missing, and test missing/invalid
  credentials.
- **Unsafe approval response:** return only safe approval metadata; do not
  serialize raw interrupt state or model messages.
- **Thread mix-up:** use one thread ID consistently for chat, checkpoint
  config, approval, and resume; test cross-thread rejection.
- **Memory and replica behavior:** state is process-local; explicitly document
  restart loss and deploy as a single process for this milestone.
- **CORS misconfiguration:** allow only configured frontend origins; reject
  wildcard origins for credentialed staff traffic.
- **Provider/API errors:** return an explicit safe error shape and log the
  failure without secrets or unmasked personal data.
