# Validation: GitHub Actions Test Check

- Feature: 08 GitHub Actions
- Branch: `feature/08-github-actions`
- Status: Hosted push matrix passed; pull-request event and primary-branch
  protection review remain pending

## Acceptance evidence

| Requirement | Evidence | Result |
|---|---|---|
| Push and pull-request triggers | Workflow declares both events; hosted push run passed; PR event awaits user-created PR | Pending |
| Python 3.12 and 3.13 matrix | Both hosted matrix jobs passed | Passed |
| Lock-enforced dependency installation | Hosted `uv sync --locked` and local `uv lock --check` | Passed |
| Offline tests without provider credentials | Both hosted jobs ran pytest without provider secrets; both passed | Passed |
| Read-only workflow permissions | Workflow grants only `contents: read`; checkout credentials are not persisted | Passed |
| Both required primary-branch matrix checks or permission limitation | Branch-protection settings are not exposed through the available GitHub integration; owner verification remains pending | Pending |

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
- GitHub Actions push run [52001091646](https://github.com/rahimx09/quickbasket-copilot/actions/runs/52001091646) — completed successfully.
- Hosted jobs `Tests (Python 3.12)` and `Tests (Python 3.13)` — both passed, including locked dependency installation and pytest; no provider secrets are defined in the workflow.
- Pull-request event verification awaits the user's PR.
- Branch protection remains unverified because repository rule settings are not available through the current GitHub integration; the owner must confirm both matrix checks are required on `main`.
