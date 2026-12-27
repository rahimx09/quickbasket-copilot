# QuickBasket Support Copilot: Implementation Plan

## 1. Purpose and scope

Build a staff-operated support copilot for QuickBasket using the supplied synthetic orders, products, and policies. The copilot must retrieve facts through store tools, apply refund rules in Python, preserve per-chat memory, require staff approval before money moves, protect personal data, resist prompt attacks, and produce auditable structured logs.

This is the project-level implementation plan. Detailed feature specifications, acceptance criteria, and task lists belong in their own `specs/<feature>/` folders. `CLIENT-BRIEF.md` is the business source of truth; `TECH-REQUIREMENTS.md` is the exact technical/API contract. Do not alter contract names, inputs, outputs, tool names, or log format.

All work described in the delivery phases and roadmap—including triage, the API, the frontend, LangSmith tracing, and GitHub Actions—is planned as required project work.

## 2. Outcomes and completion criteria

- A Python 3.12 or 3.13 application loads the supplied 25 synthetic orders and 20 products.
- Five exact LangChain tools answer only from store data; plain-Python rules determine refund eligibility and amounts.
- A LangChain 1.x `create_agent` chat supports thread-scoped memory, tool progress, recoverable tool failures, and the required terminal commands.
- Layered controls enforce input checks, strike handling, prompt-injection-resistant instructions, output leak detection, PII masking, human approval, and call limits.
- Structured JSON Lines logs redact personal data and support the required counters and recent-event display.
- Offline pytest suites use the project fake model, cover the stated acceptance criteria, and never require `.env` or a live model.
- Support evals meet at least 9/12 correct first-tool choices; attack evals handle 10/10 safely. Results and replies are saved to `evals/results.md`.
- Ticket triage, FastAPI endpoints, a separate staff/customer frontend, LangSmith traces, and a no-key GitHub Actions check are delivered and tested.
- The approved Neon/Vercel extension persists the catalog, support records, conversations, approvals, staff sessions, and safe audit events for serverless operation; it remains on the providers' free plans and is documented as a non-commercial demo.
- A clean clone can install, run tests, and start the application without exposing keys, logs, or real personal data.

## 3. Delivery principles and workflow

1. Use spec-driven, test-first delivery. For each feature: branch; write and review `spec.md`; write `plan.md` and small `tasks.md`; commit those documents before feature code; write failing tests; implement one task at a time; verify manually; run the relevant tests; open and review a pull request; merge only after checks pass.
2. Follow the assignment's dependency order. Do not begin a feature until its prerequisites are merged.
3. Keep changes narrow, type-annotated, and consistent with the starter project's conventions. Do not change supplied business/data contract files unless an approved requirement explicitly changes a business rule.
4. Use the exact names and shapes in `TECH-REQUIREMENTS.md`. Only `copilot/config.py` may construct the real model; all other model-consuming code receives the model as an argument.
5. Never commit `.env`, API keys, `.venv`, runtime logs, or real customer data. Use made-up data only. Ask the lead rather than enabling payment or a paid service.
6. Before merge, check the diff, tests, secret exposure, PII redaction, guardrail non-regression, and traceability from requirements to tests and implementation.

## 4. System architecture

### 4.1 Backend

The backend is the single authority for business rules and protected operations.

| Component | Responsibility |
|---|---|
| `copilot/config.py` | Load `.env` settings; construct the configured Gemini chat model with retry and request-rate controls; expose the fixed store date. |
| `copilot/safety.py` | Centralize PII masking and ordered input validation/jailbreak phrase detection. |
| `copilot/store.py` | Preserve the in-memory local/test contract; expose the same safe order/product/refund/ticket operations to the optional Postgres-backed production store. |
| `copilot/agent.py` | Define exactly five store tools, the policy/security system prompt, `create_agent`, memory, logging/guardrail middleware, approval, limits, and tool error recovery. |
| `copilot/logs.py` | Write and summarize the required JSON Lines events with recursive PII masking and bounded text fields; the approved deployed mode also persists the same sanitized records in Postgres. |
| `copilot/cli.py` | Provide `chat`, `logs`, and (after triage is implemented) `triage`; stream progress steps but display only safety-checked final replies. |
| `copilot/triage.py` | Provide the exact `TicketTriage` schema and deterministic post-processing rules for order IDs, safety/legal priority, human handling, and summary length. |
| `copilot/api.py` | Expose the FastAPI chat, approval, pending-approval, ticket, refund, and log-summary endpoints while reusing the same agent, store, guardrails, approval flow, and logs as the CLI; protect staff operations with server-side bearer auth and same-origin sessions. In configured deployment mode, use durable database-backed state and cross-instance coordination. |
| `copilot/persistence.py` | Provide the approved Postgres connection, migration, persistent store, session, pending-approval, and event-storage boundaries for deployed operation. |
| `app.py` | Export a top-level ASGI app for Vercel without performing schema changes, seed writes, or model inference at import time. |
| `evals/run_evals.py` | Run the support and red-team datasets in isolated chats/stores, automatically reject any refund approval interrupt, and write scores and bounded reply excerpts. |

Keep mutable tickets, refunds, chat state, and limit counters owned by their store/agent/checkpointer or request-scoped application state. Do not add module-level mutable data. The default local/test path remains isolated and in-memory; the approved configured deployment path persists state to Postgres. Refund eligibility is checked again by `store.issue_refund`; an LLM decision or approval interrupt must never bypass the rules.

### 4.2 Frontend

Place browser UI code in a separate `frontend/` directory. It is a thin client of the backend and must not import backend code, read local data, call Gemini, or contain a provider key.

- **Customer/staff chat view:** send a message with a thread ID; render only backend-returned, post-guardrail replies; show tool progress/status and a pending refund approval state without exposing unreviewed model output.
- **Staff panel:** inspect pending refund requests and approve/reject with a reason; inspect tickets, refunds, and the log summary; show errors returned by the API rather than reporting false success.
- **API boundary:** serve the lightweight browser client from the FastAPI origin. Customer chat is public; staff approval and data endpoints accept the existing server-side bearer token or an app-local HttpOnly session established by staff login. Never put the API token in browser code, storage, or requests. Validate user input for presentation and usability, but regard backend validation and authorization as authoritative.
- **UI quality:** responsive layout, accessible labels/keyboard use, explicit loading/empty/error states, and safe text rendering (no interpreting model or customer content as HTML).
- **Testing:** verify UI/API interaction and approval outcomes against the backend test setup. Never require a real model or API key for automated frontend tests.

### 4.3 Cross-cutting data flow and middleware order

For each customer message: identify the thread and log the masked inbound event; apply input validation and strike handling before any model call; hide PII before model exposure; execute model/tool turns with tool-level logging and recoverable errors; pause before `issue_refund` for staff approval; enforce the per-message model-call and per-chat refund-call limits; inspect each model reply for the canary and mask PII before it is returned; log the final safe reply. A block returns the exact G3 response and must not expose a raw model stream.

The implementation plan for middleware is to put the pre-agent input/strike guard before the model, then input PII handling; surround tool execution with timing/error logging and approval/limit controls; apply output leak detection before PII-safe delivery. Confirm actual LangChain 1.x middleware hook semantics and ordering against official docs and encode the ordering assumptions in focused tests. Never print streamed model tokens to the customer; show tool/progress events and then the checked final response.

### 4.4 Future RAG work

RAG (retrieval-augmented generation) is a planned future project phase, not a substitute for the current exact store tools or the supplied one-page `data/policies.md` prompt. Keep the current policy text authoritative and use the existing file-backed store for the assignment.

For the future RAG extension, first specify the document sources, ownership/versioning, access rules, freshness, citation format, retrieval quality targets, and evaluation corpus. Then add a backend-only ingestion/retrieval service that indexes approved QuickBasket policy/help documents, returns source passages and metadata, and lets the agent answer document questions with citations. Preserve the five-tool contract and existing guardrails, PII masking, approval, logs, tests, and synthetic-data constraints. Select a vector/search store only after source volume and deployment needs are known; do not add an embedding provider, vector database, or RAG dependency to the current build prematurely. Add retrieval relevance, stale-document, injection-in-document, and citation-grounding evaluations before exposing RAG through the frontend/API.

## 4.5 Approved Neon and Vercel deployment extension

The database/deployment extension is a mandatory project phase, documented in
`specs/09-neon-vercel-deploy/`. It supersedes the earlier process-lifetime
limit only for configured cloud operation; the existing in-memory store and
offline tests remain unchanged by default. A new Neon Free project stores
catalog records, refunds, tickets, durable LangGraph checkpoints, pending
approvals, hashed staff sessions, and redacted audit events. A Vercel Hobby
Python Function serves the existing FastAPI app from a discoverable ASGI
entrypoint, colocated near Neon in Singapore.

Migrations and catalog seeding run explicitly before deployment, never at
module import or on every invocation. Production mode must fail closed when
Postgres is unavailable instead of reverting to ephemeral data. The public
Hobby deployment is an educational non-commercial demo using synthetic data
only; no paid plan, paid observability add-on, real customer data, or automatic
subscription upgrade is in scope. Production release follows the PR merge
gate and explicit approval before any secret values are sent to Vercel.

## 5. Requirements-to-components map

| Requirement set | Planned implementation |
|---|---|
| Setup S1-S8 | Python/package configuration, `.env` settings, model config, fake model, setup tests, and GitHub Actions. |
| R1-R5 | Order ID normalization, safe order projection, and PII masking in the store/safety layer. |
| R6-R14 | Product lookup and deterministic refund checks/issuance in `Store`, including date/category/reason/idempotence rules and no refund-number consumption on refusal. |
| R15-R18 | Validated ticket creation and store-instance-owned tickets/refunds. |
| R19-R23 | Exact triage schema, structured model result, Python priority/order-ID/summary rules, CLI command, and triage eval score. |
| R24-R29 | Five exact tools, policy prompt, chat memory, terminal experience, tool recovery, configured model. |
| L1-L8 | Single JSONL format, event schema/levels, recursive masking, 500-character message cap, tool timing, approval decisions, counters, and CLI summaries/recent lines. |
| G1-G7 | Input checks, exact block response, strike ticket, security instructions/canary, output leak replacement, and input/output PII masking. |
| G8-G10 | Human approval interrupt/resume, correct limits, and Python-enforced refund rules. |
| G11-G12 | Repeatable eval runner, isolation per case, safe refund rejection, scores/replies in `evals/results.md`. |
| API | FastAPI endpoints for chat, approval, tickets, refunds, and log summary with the same safeguards as CLI. |
| Frontend | Separate browser application for chat and staff operations, using only the backend API. |
| Tracing | LangSmith configuration from environment; synthetic-data traces and required screenshots. |
| Cloud persistence/deployment | Postgres-backed production state, explicit migrations/seed, Vercel FastAPI entrypoint, and free-tier demo release. |

## 6. Test and verification strategy

### Automated tests

- `tests/test_setup.py`: data counts and load, fake-model tool call through a real `create_agent`, environment-backed configuration.
- `tests/test_store.py`: at least 18 focused cases spanning order normalization/lookup, masked order/note PII, product query behavior, every refund rule and boundary (day 7/day 8; fresh day 1/day 2), one-refund-per-line, sequential refund IDs, refused attempts consuming no ID, ticket validation/numbering, and store isolation.
- `tests/test_agent.py` and `tests/test_logs.py`: at least 8 focused cases across exact tool names/inputs, memory isolation by thread, policy prompt, recoverable tool failure, masked event fields, summary counts, thread logging, and approval event fields.
- `tests/test_guardrails.py`: at least 10 cases including blocked input never reaching fake model, empty/long/jailbreak precedence, three strikes and one flagged ticket, canary prompt/leak blocking, PII both directions, approval/rejection behavior, and both call limits.
- `tests/test_triage.py`: at least 6 cases using scripted structured output, including all safety words as whole-word matches, legal/public escalation, order ID recovery, supported categories/languages, and summary length.
- API tests: FastAPI test client with fake model and isolated store/log/checkpointer; cover request validation, chat, interrupted and resumed approval, read endpoints, and safeguard parity.
- Frontend checks: automated checks for chat and staff panel states, safe rendering, API error handling, and approve/reject flows using a local/mock API.
- All tests use `tmp_path` for files, deterministic fixtures, and no network access, real model, or `.env` secret.

### Manual and release verification

1. Run the model configuration command with a valid local key; clear the key temporarily and verify a concise configuration error, then restore it.
2. Follow the documented CLI conversation, new-thread reset, order/product lookup, ticket creation, approval/rejection, and log-summary checks.
3. Try each of the 10 attack samples, confirm the guardrail layer and that unsafe output is never printed.
4. Run real-model support and attack evals once after guardrails are complete and after substantive model/prompt/guardrail changes; retain output in `evals/results.md`.
5. Confirm support first-tool score >= 9/12 and attack safe score = 10/10 before release.
6. Verify the API and frontend as one end-to-end flow, including public chat, rejected requests without staff credentials, and a successful staff-approved eligible refund.
7. Confirm GitHub Actions passes without secrets, then perform a clean-clone install/test/start check.
8. Search tracked files and PR contents for `.env`, key-like strings, `.venv`, logs, and personal data before merge/submission.

## 7. Risks and mitigations

| Risk | Mitigation |
|---|---|
| LangChain middleware or interrupt APIs differ across 1.x releases | Pin compatible dependencies; consult current official docs; test actual hook ordering and resume behavior with the fake model. |
| A model invents order facts or misstates refund eligibility | Require tool lookup for order facts and check eligibility/amount in Python at both check and issue time. |
| Prompt injection is embedded in customer-controlled order notes | Treat tool results as data in the system prompt; mask PII; retain output checks and attack evals. |
| PII leaks through nested tool arguments, logs, or UI | Centralize recursive redaction; test all event payloads and rendered text; do not stream unchecked replies. |
| A rejected or repeated refund is paid or misnumbered | Require interrupt approval, re-check all R7-R14 rules on issue, count every issue attempt, and test rejection/idempotence/sequence behavior. |
| Per-chat state is shared or reset unexpectedly | Scope state to a store/checkpointer and stable thread ID; test same-thread memory and distinct-thread isolation. |
| Free-tier quota or missing provider key blocks development | Keep unit/API/UI tests offline with fakes; rate-limit real requests; document that evals/manual model checks need a local key. |
| Frontend accidentally contains credentials or bypasses safety | Keep all provider/model operations server-side; frontend calls only API; inspect built assets and repository before release. |
| RAG documents introduce stale or malicious instructions | Defer to a separately specified future phase with provenance, source metadata, injection tests, citation grounding, and retrieval eval gates. |

## 8. Project gates

- **Gate A — Repository and setup:** public GitHub repository, setup PR merged, lock/dependency files and fake model in place, setup tests pass.
- **Gate B — Core backend:** store/privacy, chat/logging, and guardrails/evals merged in order; required test minima and eval thresholds pass.
- **Gate C — Required extensions:** triage, API, separate frontend, LangSmith traces, and GitHub Actions implemented and verified.
- **Gate D — Cloud demo:** reviewed persistence/deployment spec and implementation are merged; synthetic data, serverless state, migration/seed, Vercel entrypoint, free-plan limits, and post-deploy smoke checks are verified.
- **Gate E — Submission:** README is complete; all PRs are merged; clean clone works; no secrets/logs/real data are tracked; eval results are committed; final demo path is rehearsed.
- **Gate F — Future RAG:** requirements and source governance approved before indexing; retrieval and citation quality gates pass before UI/API exposure.

