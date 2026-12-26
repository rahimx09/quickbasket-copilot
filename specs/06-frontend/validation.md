# Frontend validation

**Branch:** `feature/06-frontend`
**Status:** Implementation validated; awaiting commit and PR review

## Acceptance checks

| Requirement | Evidence | Result |
|---|---|---|
| Frontend and API share one origin | Browser opened the app root and completed customer and staff workflows against its same-origin API | Passed |
| Customer chat shows checked reply or generic pending status | Fake-model browser run showed the generic staff-review status; existing guardrail smoke showed the safe block reply | Passed |
| Staff login uses server-managed session only | API regression tests verify opaque HttpOnly cookie and no token in body/assets | Passed |
| Session expires/logs out and cookie flags are safe | API regression tests cover expiry/logout/SameSite/Secure behavior | Passed |
| Cookie-authenticated writes reject cross-origin requests | API regression test | Passed |
| Existing bearer API clients continue to work | API regression test | Passed |
| Pending approval queue is safe and actionable | API tests cover masking and decision validation; browser approved a synthetic eligible refund and saw the refreshed record | Passed |
| Tickets, refunds, and log summary are visible to signed-in staff | Browser staff panel loaded the records and summary; synthetic refund appeared after approval | Passed |
| Text rendering cannot execute markup | Frontend regression test | Passed |
| Loading, empty, and error states are explicit | Frontend regression tests | Passed |
| Responsive and keyboard-accessible layout | Browser smoke verified narrow layout and keyboard focus progression | Passed |
| No provider call, provider secret, or frontend dependency | Full suite used offline tests; browser approval flow used an injected fake model and temporary credentials; no frontend dependencies added | Passed |

## Commands

```powershell
uv run pytest tests/test_api.py tests/test_frontend.py
uv run pytest
uv lock --check
node --check frontend\app.js
uv run python -m py_compile copilot\api.py tests\test_api.py tests\test_frontend.py
git diff --check
```

Browser verification uses synthetic data and a local staff password. Do not
submit a real customer/model request during the UI smoke check. The browser
approval workflow used an injected fake model; no provider inference ran.

## Evidence

- Focused API/frontend tests: `uv run pytest tests/test_api.py tests/test_frontend.py` — 31 passed.
- Full suite: `uv run pytest` — 251 passed.
- Lockfile: `uv lock --check` — passed.
- JavaScript syntax: `node --check frontend\app.js` — passed.
- Python syntax: `uv run python -m py_compile copilot\api.py tests\test_api.py tests\test_frontend.py` — passed.
- Whitespace/error check: `git diff --check` — passed.
- Browser verification: customer pending-review state, staff login, safe approval queue, approval submission, and refreshed refund record passed with a fake model; guardrail block, logout, narrow layout, and keyboard focus were also checked.
- Pylance/editor diagnostics: no Python errors reported for changed Python files.
- Default model-backed `uvicorn` startup command: not run; browser server used an injected fake model and temporary credentials to avoid provider calls.
