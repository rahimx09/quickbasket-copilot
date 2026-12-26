# Plan: Frontend Chat and Staff Panel

- Spec: specs/06-frontend/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach

Keep the browser app as a dependency-free HTML/CSS/JavaScript client in its
own directory and serve it from the FastAPI origin. Add a separate
`STAFF_LOGIN_PASSWORD` exchange that creates a short-lived, opaque,
app-local session cookie; retain bearer auth for non-browser API clients.
Add a protected pending-approval projection so staff can review the existing
in-memory queue. The client never receives or stores `STAFF_API_TOKEN`.

## 2. Files

| File | New or changed | What it does |
|---|---|---|
| `frontend/index.html` | New | Accessible customer chat and staff sign-in/panel structure. |
| `frontend/styles.css` | New | Responsive layout, visible focus, and status styling. |
| `frontend/app.js` | New | Same-origin chat, staff session, approval, and records interactions; safely renders text. |
| `copilot/api.py` | Changed | Serve frontend assets, add login/logout and pending-approval routes, and authorize staff routes with bearer token or app-local session. |
| `tests/test_api.py` | Changed | Test session auth, cookie properties, expiry/logout, CSRF rejection, approval queue, and preserved bearer access. |
| `tests/test_frontend.py` | New | Verify frontend assets, safe DOM patterns, same-origin API usage, and absence of embedded credentials. |
| `.env.example` | Changed | Document `STAFF_LOGIN_PASSWORD` and local-only cookie Secure override without values. |
| `README.md` | Changed | Document API/UI start-up, staff login configuration, and local cookie setup. |
| `specs/05-backend-api/spec.md` | Changed | Record additive browser-session auth and protected approval-queue API contracts. |
| `specs/plan.md` | Changed | Clarify the same-origin frontend/session boundary. |
| `specs/roadmap.md` | Changed | Record the agreed implementation boundary for the frontend phase. |
| `specs/README.md` | Changed | List the frontend feature folder. |
| `specs/06-frontend/` | New | Frontend specification, implementation plan, tasks, and validation evidence. |

No dependency or frontend build tool is added.

## 3. Data

Login request (password is sent only to the same-origin server over HTTPS in
deployed environments):

```json
{"password":"<staff login password>"}
```

Successful login returns a generic success body and sets the opaque cookie in
`Set-Cookie`; neither the cookie value nor `STAFF_API_TOKEN` appears in JSON.

Pending queue projection:

```json
[
  {
    "thread_id": "UUIDv4",
    "pending_approvals": [
      {
        "tool": "issue_refund",
        "order_id": "QB-1001",
        "sku": "F-102",
        "reason": "damaged",
        "eligible": true,
        "amount": 520,
        "message": "Refund eligible."
      }
    ]
  }
]
```

Each decision is sent through the existing `POST /approve` contract with one
decision/reason pair per pending action.

## 4. Functions

| Function | Input | Output | Rules |
|---|---|---|---|
| `POST /staff/login` | JSON staff password | Generic success/error; sets opaque cookie on success | Constant-time comparison; missing config fails closed; no secret logging/response. |
| `POST /staff/logout` | Same-origin session cookie | Generic success; expires cookie | Invalidates this app's session. |
| Staff auth dependency | Existing bearer header or session cookie | Authorized request or 401 | Existing API token comparison retained; session state is app-local and time-limited. |
| `GET /approvals` | Staff bearer header or session cookie | Safe pending-thread list | Mask PII; never serialize raw interrupt state. |
| Existing `POST /chat` | UUIDv4 and message | Existing chat envelope | Customer view hides staff-only approval detail and shows pending status. |
| Existing `POST /approve` | Thread ID and per-action decisions | Existing checked outcome | Cookie-authenticated writes must be same-origin; bearer clients remain supported. |
| `GET /tickets`, `/refunds`, `/logs/summary` | Staff bearer header or session cookie | Existing safe projections | Preserve auth and masking contract. |

## 5. Screens

1. **Customer chat:** message list, labeled input, send/new-chat controls,
   live progress/status, checked replies, and a generic staff-review notice.
2. **Staff sign-in:** password input, submit control, and safe auth/config error.
3. **Staff panel:** pending approval cards with one decision and reason per
   action, ticket/refund/log-summary views, refresh/logout controls, and
   explicit loading/empty/error states.

## 6. Test plan

| Test name | Checks criterion | Test file |
|---|---|---|
| `test_UI3_login_creates_opaque_staff_session` | UI-3a, UI-4a | `tests/test_api.py` |
| `test_UI3_login_fails_closed_without_password_config` | UI-3b | `tests/test_api.py` |
| `test_UI4_expired_and_logged_out_sessions_are_rejected` | UI-4b | `tests/test_api.py` |
| `test_UI5_cookie_write_rejects_cross_origin` | UI-5a | `tests/test_api.py` |
| `test_UI5_bearer_auth_remains_supported` | UI-5b | `tests/test_api.py` |
| `test_UI6_pending_approval_queue_returns_safe_projection` | UI-6a | `tests/test_api.py` |
| `test_UI6_approval_requires_all_decisions_and_reasons` | UI-6b | `tests/test_api.py` |
| `test_UI7_session_can_read_staff_projections` | UI-7a | `tests/test_api.py` |
| `test_UI8_frontend_assets_use_safe_same_origin_patterns` | UI-1a, UI-8a | `tests/test_frontend.py` |
| `test_UI2_customer_view_hides_staff_approval_detail` | UI-2a, UI-2b | `tests/test_frontend.py` |
| `test_UI9_frontend_has_explicit_recoverable_states` | UI-9a | `tests/test_frontend.py` |
| Browser verification | UI-2, UI-6, UI-10 | Manual local browser check; no model invocation. |

## 7. Risks

- **Staff bearer token leakage:** never inject it into HTML or JavaScript; use
  only server configuration and opaque HttpOnly session identifiers.
- **Session theft/CSRF:** use short-lived app-local sessions, HttpOnly,
  SameSite=Strict, Secure-by-default cookies, and same-origin validation for
  cookie-authenticated writes.
- **Memory lifecycle:** process restart invalidates sessions and pending
  approvals; show explicit sign-in/not-pending states.
- **Unsafe rendering:** render all external text with text-only DOM APIs and
  test markup-like input remains inert.
- **Cross-origin drift:** serve the browser app and API from one origin; keep
  API CORS restrictive for any separately configured trusted origin.
