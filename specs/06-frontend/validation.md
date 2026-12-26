# Frontend validation

**Branch:** `feature/06-frontend`
**Status:** Planned

## Acceptance checks

| Requirement | Evidence | Result |
|---|---|---|
| Frontend and API share one origin | Browser opens service root and calls only same-origin routes | Pending |
| Customer chat shows checked reply or generic pending status | Browser/API tests; no staff-only details shown to customer | Pending |
| Staff login uses server-managed session only | API tests verify opaque HttpOnly cookie and no token in body/assets | Pending |
| Session expires/logs out and cookie flags are safe | API tests for expiry/logout/SameSite/Secure behavior | Pending |
| Cookie-authenticated writes reject cross-origin requests | API regression test | Pending |
| Existing bearer API clients continue to work | API regression test | Pending |
| Pending approval queue is safe and actionable | API tests cover masking, one decision/reason per action, and successful resume | Pending |
| Tickets, refunds, and log summary are visible to signed-in staff | API and browser checks | Pending |
| Text rendering cannot execute markup | Frontend test and browser check | Pending |
| Loading, empty, and error states are explicit | Frontend test and browser check | Pending |
| Responsive and keyboard-accessible layout | Manual narrow-screen and keyboard pass | Pending |
| No provider call, provider secret, or frontend dependency | Offline test suite, static asset inspection, dependency diff | Pending |

## Commands

```powershell
uv run pytest tests/test_api.py tests/test_frontend.py
uv run pytest
uv run uvicorn copilot.api:create_app --factory
```

Browser verification uses synthetic data and a local staff password. Do not
submit a real customer/model request during the UI smoke check.

## Evidence

- API-focused tests: pending implementation.
- Frontend tests: pending implementation.
- Full tests: pending implementation.
- Browser verification: pending implementation.
- Pylance/editor diagnostics: pending implementation.
