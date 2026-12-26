# Plan: GitHub Actions Test Check

- Spec: `specs/08-github-actions/spec.md`
- Branch: `feature/08-github-actions`

> This plan implements the checked CI behavior without adding runtime
> dependencies or exposing credentials.

## 1. Approach

Add a single GitHub Actions workflow triggered by every push and pull request.
Use a Python 3.12/3.13 matrix, immutable references for the official checkout
and uv setup actions, and the repository's committed `uv.lock`. Install with
lock enforcement and run the complete fake-backed pytest suite. Grant only
read access to repository contents; do not define secrets, deploy, publish, or
run the real-model evals. Check whether the matrix test status can be required
for merges and report any repository-permission limitation.

## 2. Files

| File | New or changed | What it does |
|---|---|---|
| `.github/workflows/tests.yml` | New | Runs locked dependency installation and pytest on pushes and pull requests for Python 3.12 and 3.13. |
| `specs/08-github-actions/spec.md` | New | Defines the CI behavior and acceptance criteria. |
| `specs/08-github-actions/plan.md` | New | Records implementation and validation choices. |
| `specs/08-github-actions/tasks.md` | New | Tracks spec-first implementation and verification. |
| `specs/08-github-actions/validation.md` | New | Records local, remote-run, and branch-protection evidence. |
| `specs/README.md` | Changed | Lists the Phase 9 specification folder. |

## 3. Data

No application data or secrets are added. The workflow consumes `uv.lock` and
the repository files, and runs with no provider credentials.

## 4. Functions

No Python functions or application contracts change.

## 5. Screens

No product UI changes. Contributors see the workflow result and per-version
test status in the repository's Actions and pull request checks.

## 6. Test plan

| Test name | Checks criterion | Test file |
|---|---|---|
| Workflow trigger review | GH1-a | `.github/workflows/tests.yml` |
| Python matrix review | GH2-a | `.github/workflows/tests.yml` |
| Locked install and offline suite | GH3-a, GH4-a | GitHub Actions run; local `uv sync --locked` and `uv run --locked pytest` |
| Workflow permissions review | GH5-a | `.github/workflows/tests.yml` |
| Required status check review | GH6-a | Repository branch rules require both matrix checks and successful Actions runs |

## 7. Risks

- A wrong immutable action reference or invalid workflow syntax can prevent
  the workflow from starting; review official action releases and verify the
  remote run after pushing.
- A restrictive lock can expose platform/runtime incompatibility; both
  supported Python versions must pass rather than being skipped.
- Branch protection is a repository setting outside the workflow. Record
  whether it was verified and avoid claiming enforcement without evidence.
