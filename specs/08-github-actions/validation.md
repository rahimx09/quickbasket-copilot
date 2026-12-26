# Validation: GitHub Actions Test Check

- Feature: 08 GitHub Actions
- Branch: `feature/08-github-actions`
- Status: Specification checked; workflow implementation not started

## Acceptance evidence

| Requirement | Evidence | Result |
|---|---|---|
| Push and pull-request triggers | Pending workflow implementation and hosted run | Pending |
| Python 3.12 and 3.13 matrix | Pending workflow implementation and hosted run | Pending |
| Lock-enforced dependency installation | Pending local and hosted checks | Pending |
| Offline tests without provider credentials | Pending local and hosted checks | Pending |
| Read-only workflow permissions | Pending workflow review | Pending |
| Required primary-branch check or permission limitation | Pending repository-settings review | Pending |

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
- Local workflow validation, hosted runs, and branch-rule status: pending.
