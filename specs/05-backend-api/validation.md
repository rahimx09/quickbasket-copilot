# Backend API validation

**Branch:** `feature/05-backend-api`
**Status:** Automated checks passed

## Acceptance checks

| Requirement | Evidence | Result |
|---|---|---|
| Customer chat uses guarded agent and same thread ID | Offline request test checks checkpoint config and safe response shape | Pass |
| Completed and pending outcomes are distinct | Assert exactly one of checked reply or safe approval details is present | Pass |
| Staff approval resumes the correct thread | Approve/reject integration tests with fake model and checkpointer | Pass |
| Concurrent approval cannot execute an action twice | Concurrent approve requests for one thread; assert one tool execution | Pass |
| Refund safety is unchanged | Rejection creates no refund; approval calls existing Python-validated tool flow | Pass |
| Staff routes require token | Missing, malformed, and invalid token cases return 401 without data access | Pass |
| Missing token configuration fails closed | Application factory configuration test | Pass |
| Tickets, refunds, and logs remain private | Authorized projection tests, PII masking, and unauthorized access tests | Pass |
| Guardrails remain active on public chat | Blocked input does not reach fake model and returns existing safe block response | Pass |
| Errors do not expose internals | Assert responses contain no traceback, token, or unchecked reply | Pass |
| CORS is restricted | Configured allowed origin succeeds; unconfigured origin is not allowed | Pass |
| In-memory lifecycle is explicit | Same-process thread continuity and independent app state tests | Pass |
| Existing behavior is preserved | Full offline test suite and CLI regression tests | Pass |

## Commands

```powershell
uv run pytest tests/test_api.py
uv run pytest
uv run uvicorn copilot.api:create_app --factory
```

The API smoke run requires local model configuration and a local staff token.
Tests use fakes and temporary paths, with no network or API key.

## Evidence

- `uv run pytest tests/test_api.py`: passed, 19 tests.
- `uv run pytest`: passed, 239 tests.
- `uv lock --check`: passed.
- `uv run python -m py_compile copilot\api.py tests\test_api.py`: passed.
- `git diff --check`: passed.
- Editor diagnostics: no errors reported for `copilot/api.py` or `tests/test_api.py`.
- API smoke check: passed with local Uvicorn; OpenAPI and authorized ticket/refund routes returned 200, unauthenticated tickets returned 401, and configured CORS preflight was allowed. Used a temporary local staff token; no model inference was invoked.
- API review found a concurrent-approval race; per-thread serialization and a regression test were added.
