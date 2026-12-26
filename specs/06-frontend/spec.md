# Spec: Frontend Chat and Staff Panel

- Feature: 06 Frontend
- Status: Checked

> A spec says WHAT and WHY. Do not define implementation files or libraries here.

## 1. Goal

Give customers a safe browser chat and give staff a private panel to review
pending refunds and support records. Keep all model calls, business rules,
staff API credentials, and authoritative state on the backend.

## 2. User stories

- As a customer, I want to chat in a browser and see the checked answer or a
  clear status so I can get support without seeing internal model output.
- As a staff member, I want to sign in, review pending refunds, decide with a
  reason, and inspect tickets, refunds, and log counts.
- As a keyboard or screen-reader user, I want the chat and staff panel to be
  usable with accessible labels, status announcements, and responsive layout.

## 3. Rules

- **UI-1:** The browser client is a separate, lightweight frontend and talks
  only to the same-origin QuickBasket API. It never reads local data or calls
  a model/provider.
- **UI-2:** Customer chat creates a UUIDv4 thread, sends messages through the
  guarded chat API, and displays only its checked reply. A pending refund is
  described to the customer as awaiting staff review; staff-only refund
  details are not shown in the customer view.
- **UI-3:** The staff panel requires an explicit login. A server-configured
  staff login password is exchanged for an opaque, server-validated session.
  The staff API bearer token remains server-only and is never sent to or
  embedded in browser code.
- **UI-4:** Staff sessions use an HttpOnly, SameSite=Strict cookie, expire
  after 30 minutes, and are held in memory by the running app. The cookie is
  Secure by default; local HTTP development may explicitly disable Secure.
  Logout expires the cookie and invalidates the session.
- **UI-5:** Cookie-authenticated writes are same-origin only. Existing
  bearer-authenticated staff API clients continue to work.
- **UI-6:** Staff can view the pending-approval queue and see only safe,
  PII-masked approval details. A decision includes a valid approve/reject
  choice and a non-empty reason for every pending action in that thread.
- **UI-7:** Staff can view tickets, refunds, and the log summary using
  authenticated backend projections; the UI does not reconstruct business
  rules or claim a write succeeded before the API confirms it.
- **UI-8:** Customer and staff text is rendered as text, never executable
  HTML. No provider credential or staff API token is included in frontend
  assets, browser storage, logs, or network payloads.
- **UI-9:** Loading, empty, pending, unauthorized, network-error, and API-error
  states are explicit and recoverable. An expired session returns staff to
  sign-in without reporting a successful operation.
- **UI-10:** The layout is responsive and supports keyboard navigation,
  visible focus, labels, and screen-reader status announcements.
- **UI-11:** Frontend and API checks use synthetic data and fake models; they
  require no network access, provider key, paid service, or new frontend
  package.

## 4. Acceptance criteria

- **UI-1a:** Given the service is running, when a browser opens the root page,
  then the frontend loads from the same origin and calls only the local API.
- **UI-2a:** Given a new chat, when a customer submits a message, then the
  browser sends a UUIDv4 thread ID and shows the returned checked reply.
- **UI-2b:** Given the API returns pending approval details, when the customer
  view updates, then it shows a generic staff-review status without refund
  amount, reason, SKU, or raw model output.
- **UI-3a:** Given a valid staff login password, when staff sign in, then the
  server sets an opaque HttpOnly session cookie and returns no password,
  session ID, or staff API bearer token in the response body.
- **UI-3b:** Given a wrong password or missing login configuration, when login
  is attempted, then the request fails safely and staff endpoints remain
  protected.
- **UI-4a:** Given an active session, when staff access the panel, then only
  the server-managed session cookie authorizes the panel; browser JavaScript
  cannot read it.
- **UI-4b:** Given an expired, logged-out, or restarted-process session, when a
  staff route is called, then it returns an authorization error and the UI
  requires sign-in again.
- **UI-5a:** Given a cross-origin browser request using a session cookie, when
  it attempts a state-changing staff operation, then the API rejects it.
- **UI-5b:** Given an existing authorized bearer API client, when it calls
  staff routes, then bearer authentication remains supported.
- **UI-6a:** Given pending approvals, when authorized staff load the queue,
  then each thread and safe approval detail is listed without raw interrupt
  state or unmasked PII.
- **UI-6b:** Given staff submit decisions for a pending thread, when the API
  confirms the decision, then the UI refreshes the queue; invalid/missing
  reasons or failed requests are shown as errors without false success.
- **UI-7a:** Given an authenticated staff session, when staff open each
  records view, then tickets, refunds, and log summary come from the API.
- **UI-8a:** Given markup-like customer text or a staff-provided reason, when
  rendered, then it remains inert text and no token appears in assets,
  browser storage, or request payloads.
- **UI-9a:** Given a loading, empty, unauthorized, or failed API response, when
  it occurs, then the corresponding status is visible and the UI can retry or
  sign in without claiming success.
- **UI-10a:** Given a keyboard-only or narrow-screen user, when they navigate
  chat and staff workflows, then controls remain labeled, focus-visible, and
  operable without horizontal overflow.
- **UI-11a:** Given offline fakes and temporary paths, when tests run, then
  they verify API/session/approval behavior without provider calls or external
  services.

## 5. Edge cases

- A missing `STAFF_LOGIN_PASSWORD` disables browser staff login with an
  explicit safe error; bearer-protected API access is not disabled or made
  public.
- A process restart clears staff sessions and pending in-memory approvals;
  the UI handles the resulting unauthorized or not-pending response.
- Multiple pending actions in one thread require one decision and reason for
  each action before submission.
- A customer refresh/new-chat action must not reuse another customer's thread
  ID; no chat transcript or staff credential is written to persistent browser
  storage.
- If an API request fails after submission, the UI shows an unknown/failure
  status and refreshes authoritative state before claiming completion.

## 6. Not included

- Public customer accounts, customer identity, or saved chat transcripts.
- Multiple staff identities/roles, password reset, or self-registration.
- Third-party identity providers, hosted frontend platforms, or database
  persistence.
- New business rules, refund eligibility decisions, or direct model calls in
  the browser.

## 7. Questions and client answers

| Question | Client's answer |
|---|---|
| How should the browser access protected staff routes while keeping the API bearer token server-side? | Use a same-origin backend-for-frontend/session boundary; the token stays server-side. |

## 8. Change log

- v1 (2026-12-26): First version; approved same-origin staff-session approach.
