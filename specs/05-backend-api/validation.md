# Backend API validation

**Branch:** `feature/05-backend-api`
**Status:** Planned

## Acceptance checks

| Requirement | Evidence | Result |
|---|---|---|
| Customer chat uses guarded agent and same thread ID | Offline request test checks checkpoint config and safe response shape | Pending |
| Completed and pending outcomes are distinct | Assert exactly one of checked reply or safe approval details is present | Pending |
| Staff approval resumes the correct thread | Approve/reject integration tests with fake model and checkpointer | Pending |
| Refund safety is unchanged | Rejection creates no refund; approval calls existing Python-validated tool flow | Pending |
| Staff routes require token | Missing, malformed, and invalid token cases return 401 without data access | Pending |
| Missing token configuration fails closed | Application factory configuration test | Pending |
| Tickets, refunds, and logs remain private | Authorized projection tests; unauthorized access tests | Pending |
| Guardrails remain active on public chat | Blocked input does not reach fake model and returns existing safe block response | Pending |
| Errors do not expose internals | Assert responses contain no traceback, token, or unchecked reply | Pending |
| CORS is restricted | Configured allowed origin succeeds; unconfigured origin is not allowed | Pending |
| In-memory lifecycle is explicit | Same-process thread continuity and independent app state tests | Pending |
| Existing behavior is preserved | Full offline test suite and CLI regression tests | Pending |

## Commands

```powershell
uv run pytest tests/test_api.py
uv run pytest
uv run uvicorn copilot.api:create_app --factory
```

The API smoke run requires local model configuration and a local staff token.
Tests must use fakes and temporary paths, with no network or API key.

## Evidence

- API-focused tests: pending implementation.
- Full tests: pending implementation.
- Pylance diagnostics: pending implementation.
- API smoke check: pending implementation.
- Security/auth review: pending implementation.
