# Validation: GitHub Actions Test Check

- Feature: 08 GitHub Actions
- Branch: `feature/08-github-actions`
- Status: Workflow implemented and locally validated; hosted matrix run and
  primary-branch protection review pending

## Acceptance evidence

| Requirement | Evidence | Result |
|---|---|---|
| Push and pull-request triggers | Workflow declares both events without branch filters; hosted run pending | Pending |
| Python 3.12 and 3.13 matrix | Matrix is configured; hosted run pending | Pending |
| Lock-enforced dependency installation | Local `uv sync --locked` and `uv lock --check` | Passed |
| Offline tests without provider credentials | Local fake-backed suite passed; hosted run without secrets pending | Pending |
| Read-only workflow permissions | Workflow grants only `contents: read`; checkout credentials are not persisted | Passed |
| Both required primary-branch matrix checks or permission limitation | Repository settings not yet verified | Pending |

## Commands

```powershell
uv sync --locked
uv run --locked pytest
git diff --check
```

## Evidence

- Repository support range: Python `>=3.12,<3.14`.
- The existing pytest suite uses fake models; `tests/conftest.py` forces
  LangSmith tracing off.
- Official GitHub Actions workflow syntax and Astral `setup-uv` documentation
  reviewed before implementation.
- `uv sync --locked` — passed.
- `uv run --locked pytest` — 253 passed in 6.71s on local Python 3.13.
- `uv lock --check` — passed.
- `git diff --check` — passed.
- Python 3.12 hosted result and branch-rule status: pending.
