# Tasks: Frontend Chat and Staff Panel

- Plan: specs/06-frontend/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] 1 (UI-1..UI-11): Commit the checked frontend spec, plan, tasks, and validation checklist before implementation | Files: `specs/06-frontend/`, `specs/05-backend-api/spec.md`, `specs/05-backend-api/plan.md`, `specs/plan.md`, `specs/roadmap.md`, `specs/README.md` | Done when: documentation diff is checked and committed on `feature/06-frontend`.
- [ ] 2 (UI-3..UI-7): Add failing API tests for staff sessions, pending approvals, and cookie-authenticated writes | Files: `tests/test_api.py` | Done when: tests cover missing/wrong password, cookie flags, session expiry/logout, cross-origin rejection, pending queue masking, and bearer compatibility.
- [ ] 3 (UI-3..UI-7): Implement same-origin staff login/session and pending-approval API | Files: `copilot/api.py`, `tests/test_api.py` | Done when: session never exposes the API token, unauthorized staff access fails, and pending approvals return safe projections.
- [ ] 4 (UI-1..UI-10): Add dependency-free accessible frontend assets | Files: `frontend/index.html`, `frontend/styles.css`, `frontend/app.js` | Done when: customer chat and authenticated staff workflows use same-origin endpoints and safely render text.
- [ ] 5 (UI-1..UI-11): Add offline frontend checks and environment/run documentation | Files: `tests/test_frontend.py`, `.env.example`, `README.md` | Done when: checks cover safe assets/states and local startup configuration is documented without secrets.
- [ ] Last (UI-1..UI-11): Run focused and full checks, perform browser verification, update validation evidence, inspect and commit the complete diff, then push | Files: all Phase 7 implementation files | Done when: tests and manual verification pass; pause at the user's PR merge gate.
