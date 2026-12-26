# Spec: Backend API

- Feature: 05 Backend API
- Status: Checked

> A spec says WHAT and WHY. Do not define implementation files or libraries here.

## 1. Goal

Provide a network API for customer chat and staff support while retaining the
existing backend's guardrails, refund approval, privacy, and store rules.
Customer chat is public; staff-only operations require authorization.

## 2. User stories

- As a customer, I want to send a message and receive only a checked reply so
  I can get support without bypassing the chat safety controls.
- As a staff member, I want to review and approve or reject a pending refund
  so that money cannot move without staff authorization.
- As a staff member, I want to view tickets, refunds, and log summaries so I
  can follow up on support issues.

## 3. Rules

- **API-1:** `POST /chat` accepts a thread ID and one message and runs the same
  guarded support agent used by the CLI. Thread IDs are UUIDv4 values to make
  public thread identifiers unguessable.
- **API-2:** A chat response contains the thread ID and exactly one safe
  outcome: a checked assistant reply or a list of pending approval details.
  Never expose unchecked model output.
- **API-3:** `POST /approve` accepts a thread ID and one decision/reason pair
  per pending action; it resumes only that thread's pending approval, and
  concurrent requests cannot resume the same approval more than once.
- **API-3c:** A customer cannot append a message to a thread paused for staff
  approval; the API returns a generic conflict without revealing pending
  approval details.
- **API-4:** Rejecting a refund never invokes the refund operation. Approving
  resumes the existing human-in-the-loop flow, where Python rechecks all
  refund rules.
- **API-5:** `GET /tickets`, `GET /refunds`, and `GET /logs/summary` are
  staff-only, mask PII in displayed ticket/refund text, and return only the
  existing safe projections.
- **API-6:** Staff endpoints require either the server-configured bearer token
  or a valid server-managed same-origin session. Missing configuration must
  not leave staff endpoints unprotected. Never log or return the API token.
- **API-7:** The customer chat route is public, but retains existing message
  validation, prompt-injection protections, PII masking, model/tool limits,
  output checks, refund approval, and logging.
- **API-8:** Errors use a consistent JSON shape, do not report false success,
  and do not expose stack traces, credentials, or unchecked model output. Use
  `{"error":{"code":"...","message":"..."}}`.
- **API-9:** State remains in memory under the existing project contract.
  Chats, pending approvals, tickets, and refunds are available only for the
  lifetime of the running service process; no persistence or multi-instance
  synchronization is promised.
- **API-10:** Automated API tests use injected fake models and isolated stores,
  require no network/provider credentials, and preserve existing CLI behavior.
- **API-11:** Browser cross-origin access is restricted to configured trusted
  frontend origins; wildcard origins are not allowed.
- **API-12:** Browser staff login uses a separate server-configured password
  to create an opaque, short-lived, app-local session cookie. The cookie is
  HttpOnly and SameSite=Strict, Secure by default, and invalidated on logout.
  The API bearer token is never supplied to browser code.
- **API-13:** `GET /approvals` is staff-only and returns only safe, PII-masked
  projections of pending actions; raw interrupt/checkpoint state is never
  serialized.

## 4. Acceptance criteria

- **API-1a:** Given a UUIDv4 `thread_id` and `message`, when `POST /chat` is
  called, then it executes the guarded agent with that thread ID and returns a
  response associated with the same thread.
- **API-2a:** Given a completed agent turn, when the response is serialized,
  then it contains the checked reply and no pending-approval details or
  intermediate model text.
- **API-2b:** Given an agent pause for refund approval, when the response is
  serialized, then it contains pending safe approval details and no unchecked
  assistant reply.
- **API-3a:** Given a pending approval in the requested thread, when an
  authorized staff member submits one valid decision and non-empty reason for
  each pending action, then those decisions resume that thread and return
  either the next pending approval or a checked completed reply.
- **API-3b:** Given no pending approval for the thread, when approval is
  submitted, then the API returns a client error without resuming unrelated
  conversation state.
- **API-3c:** Given a thread paused for staff approval, when a public chat
  request targets that thread, then it returns HTTP 409 without invoking the
  model or disclosing the pending action.
- **API-3d:** Given simultaneous authorized decisions for the same pending
  approval, when they reach the service, then at most one resumes the agent
  and the other receives a conflict.
- **API-4a:** Given a rejected refund request, when the staff decision is
  submitted, then the refund list remains unchanged and the rejection reason
  is recorded through the existing log contract.
- **API-4b:** Given an approved request that fails a Python refund rule, when
  approval is resumed, then the refund is not recorded.
- **API-5a:** Given a valid staff bearer token, when each staff GET endpoint
  succeeds, then the response contains the current safe tickets, refunds, or
  log summary.
- **API-6a:** Given a missing, invalid, or malformed bearer token, when any
  staff endpoint is called, then it returns HTTP 401 and performs no protected
  operation.
- **API-6b:** Given the staff token is absent from server configuration, when
  the application is created for service, then startup fails clearly instead
  of exposing the staff endpoints without authentication.
- **API-7a:** Given a message blocked by an existing guardrail, when public
  chat is called, then the existing safe block response is returned without
  invoking the model and the block is logged according to the existing
  contract.
- **API-8a:** Given malformed request data, an unknown thread, or an internal
  failure, when the API responds, then the status and JSON error are explicit
  and contain no traceback, secret, or raw unchecked model output.
- **API-9a:** Given two requests on the same thread to one service process,
  when the second request runs, then it resumes the same conversation; a
  process restart clears in-memory state.
- **API-10a:** Given offline fakes and temporary paths, when API tests run,
  then they do not call a real model, access the network, or alter the
  existing CLI command behavior.
- **API-11a:** Given a configured trusted frontend origin, when it makes a
  browser request, then the origin is allowed; an unconfigured origin is not
  granted cross-origin access.
- **API-12a:** Given the configured staff login password, when a staff member
  signs in from the same origin, then the service sets an opaque HttpOnly
  session cookie without returning the password or bearer token.
- **API-12b:** Given an invalid password, missing login configuration, expired
  session, or logged-out session, when a staff route is called, then the
  request is rejected without weakening existing bearer authentication.
- **API-12c:** Given a cookie-authenticated state-changing staff request from a
  different origin, when it reaches the service, then it is rejected.
- **API-13a:** Given pending refund actions, when an authorized staff member
  requests the approval queue, then the response contains only thread IDs and
  safe masked approval details.

## 5. Edge cases

- Empty and oversized customer messages follow existing guardrail responses,
  not an API-only bypass or a success-shaped default.
- An approval decision without a reason, with an unsupported decision, or for
  a thread that is not paused is rejected and does not execute a refund.
- A malformed or non-UUIDv4 thread ID is rejected before the agent runs.
- The process may restart between a chat pause and staff approval; in-memory
  pending state is lost, and approval must fail explicitly.
- Internal errors are reported without leaking raw exception details to the
  caller; the server's safe error logging policy applies.
- The frontend is served on the API origin. Any cross-origin browser access
  remains restricted to configured trusted origins, not a wildcard.
- Multiple workers or replicas do not share in-memory chats, approvals,
  tickets, or refunds and are outside this phase's guarantees.

## 6. Not included

- Persistent database/storage, multi-worker synchronization, or durable
  approval state.
- Changes to the store's refund policy, business rules, or existing CLI.
- Customer login or identity management; chat is public by design.
- Public staff self-registration or third-party identity-provider integration.
- Deployment to a specific cloud provider or payment/external customer
  integration.
- Frontend implementation; this API will be consumed by the later frontend
  milestone, which must not embed or persist the server-side staff token.

## 7. Questions and client answers

| Question | Client's answer |
|---|---|
| May the API be publicly deployed, and how should staff operations authenticate? | Public API; require a server-side bearer token for staff-only endpoints. Customer chat remains public. |
| May the API milestone add its planned packages? | Approved: `fastapi`, `uvicorn`, and `httpx`. |
| How should the browser access protected staff routes without exposing the API bearer token? | Use same-origin staff login and an opaque server-managed session; keep bearer authentication for non-browser API clients. |

## 8. Change log

- v1 (2026-12-26): Initial API feature specification.
- v2 (2026-12-26): Add same-origin staff sessions and a protected pending-approval projection for the frontend.
