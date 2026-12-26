# Tasks: GitHub Actions Test Check

- Plan: `specs/08-github-actions/plan.md`

> Commit this checked spec, plan, and task list before implementation. Tick
> tasks only after their checks pass.

- [x] 1 (GH1-GH6): Define CI scope, acceptance criteria, permissions, and validation plan | Files: `specs/08-github-actions/`, `specs/README.md` | Done when: checked spec, plan, tasks, and validation are committed before workflow implementation.
- [ ] 2 (GH1-GH5): Add the offline GitHub Actions workflow | Files: `.github/workflows/tests.yml` | Done when: every push and pull request runs locked pytest for Python 3.12 and 3.13 with read-only permissions and no secrets.
- [ ] 3 (GH3-GH5): Validate the workflow locally | Files: `.github/workflows/tests.yml`, `specs/08-github-actions/validation.md` | Done when: locked install, full pytest, and workflow syntax checks pass without model or tracing credentials.
- [ ] 4 (GH1-GH4): Verify hosted CI results | Files: GitHub Actions, `specs/08-github-actions/validation.md` | Done when: a clean GitHub runner reports passing tests for both supported Python versions.
- [ ] 5 (GH6): Verify primary-branch protection status | Files: GitHub repository settings, `specs/08-github-actions/validation.md` | Done when: the passing test check is required for merges, or the exact permission/owner-action limitation is recorded.
- [ ] Last (GH1-GH6): Review the full diff and prepare the feature branch for PR review | Files: Phase 9 files | Done when: checks and validation are truthful, no secrets are staged, and the branch is pushed for the user's PR.
