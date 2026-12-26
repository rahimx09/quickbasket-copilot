# Tasks: GitHub Actions Test Check

- Plan: `specs/08-github-actions/plan.md`

> Commit this checked spec, plan, and task list before implementation. Tick
> tasks only after their checks pass.

- [x] 1 (GH1-GH6): Define CI scope, acceptance criteria, permissions, and validation plan | Files: `specs/08-github-actions/`, `specs/README.md` | Done when: checked spec, plan, tasks, and validation are committed before workflow implementation.
- [x] 2 (GH1-GH5): Add the offline GitHub Actions workflow | Files: `.github/workflows/tests.yml` | Done when: the workflow declares push and pull-request triggers, the Python matrix, locked tests, and read-only permissions.
- [x] 3 (GH3-GH5): Validate the workflow locally | Files: `.github/workflows/tests.yml`, `specs/08-github-actions/validation.md` | Done when: locked install and the full fake-backed pytest suite pass locally.
- [ ] 4 (GH1-GH4): Verify hosted CI results | Files: GitHub Actions, `specs/08-github-actions/validation.md` | Done when: a clean GitHub runner reports passing tests for both supported Python versions.
- [ ] 5 (GH6): Verify primary-branch protection status | Files: GitHub repository settings, `specs/08-github-actions/validation.md` | Done when: both Python matrix checks are required for merges, or the exact permission/owner-action limitation is recorded.
- [ ] Last (GH1-GH6): Review the full diff and prepare the feature branch for PR review | Files: Phase 9 files | Done when: checks and validation are truthful, no secrets are staged, and the branch is pushed for the user's PR.
