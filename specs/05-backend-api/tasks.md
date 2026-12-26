# Tasks: Backend API

- Plan: specs/05-backend-api/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] 1 (API-1..API-11): Commit the API specification, project-plan updates, and validation checklist before implementation | Files: `specs/05-backend-api/`, `specs/plan.md`, `specs/roadmap.md`, `specs/README.md`, `README.md` | Done when: documentation diff is checked and committed on `feature/05-backend-api`.
- [x] 2 (API-1..API-11): Add approved dependencies and API-focused offline tests | Files: `pyproject.toml`, `uv.lock`, `tests/test_api.py` | Done when: tests cover route, auth, guardrail, approval, error, CORS, and state criteria.
- [x] 3 (API-1..API-3): Implement the application factory and guarded chat endpoint | Files: `copilot/api.py`, `tests/test_api.py` | Done when: UUIDv4 threads, checked-reply and approval-pause responses, and pending-thread conflicts pass.
- [x] 4 (API-3..API-6): Implement staff bearer authorization, serialized approval resume, and read endpoints | Files: `copilot/api.py`, `tests/test_api.py` | Done when: auth failures do not expose or mutate protected data, concurrent approvals cannot execute one action twice, and approval follows existing HIL rules.
- [x] 5 (API-7..API-11): Complete safe error handling, configured CORS, and per-process state behavior | Files: `copilot/api.py`, `.env.example`, `tests/test_api.py` | Done when: guardrails remain active and no secret/raw reply leaks through responses, errors, or logs.
- [x] Last (API-1..API-11): Run `uv run pytest`, update validation evidence, inspect and commit the complete diff, then push the feature branch | Files: all Phase 6 implementation files | Done when: offline tests and diagnostics pass; pause for the user's PR merge gate.
