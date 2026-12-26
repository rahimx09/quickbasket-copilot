# Spec: GitHub Actions Test Check

- Feature: 08 GitHub Actions
- Branch: `feature/08-github-actions`
- Status: Checked
- Source: Phase 9 in `specs/roadmap.md`, S8 in `TECH-REQUIREMENTS.md`

> A spec says WHAT and WHY. Do not define implementation details here.

## 1. Goal

Run the project's offline tests automatically for changes, so regressions are
noticed before code is merged and contributors do not need provider credentials
to validate the repository.

## 2. User stories

- As a contributor, I want pushes and pull requests checked automatically, so
  I can catch regressions before merging.
- As a repository maintainer, I want the check to use the project's supported
  Python versions and locked dependencies, so results are repeatable.

## 3. Rules

- **GH1:** Every push and pull request runs the automated test check.
- **GH2:** The check covers Python 3.12 and 3.13, the supported project range.
- **GH3:** Dependency installation uses the committed lock file and fails if
  the lock file is out of date; CI does not rewrite it.
- **GH4:** Tests run without `.env`, provider credentials, external model
  calls, or paid services.
- **GH5:** The workflow receives only the permissions it needs to read source
  code; it does not publish artifacts or modify the repository.
- **GH6:** The primary branch requires both Python matrix checks before merge
  when repository settings and permissions allow. If this cannot be enabled,
  the limitation is recorded accurately.

## 4. Acceptance criteria

- **GH1-a:** Given a commit is pushed to any branch or a pull request is
  opened/updated, when GitHub processes the event, then the test workflow runs.
- **GH2-a:** Given a workflow run starts, when its test jobs execute, then
  Python 3.12 and 3.13 each run the full pytest suite.
- **GH3-a:** Given dependencies are installed, when the lock file is stale or
  missing, then the workflow fails without modifying tracked dependency files.
- **GH4-a:** Given no `.env`, Google key, or LangSmith key is available, when
  the tests run, then they complete using the repository's offline fakes.
- **GH5-a:** Given the workflow executes, when its token is issued, then it
  has read-only source access and cannot push, publish, or change settings.
- **GH6-a:** Given repository rules can be administered, when the workflow is
  added to the primary branch, then both Python matrix checks are required
  before merging;
  otherwise, validation records that the setting remains an owner action.

## 5. Edge cases

- Pull requests from forks run without secrets or elevated permissions.
- Python 3.12 or 3.13 incompatibility with the lock or tests fails that matrix
  job instead of silently skipping the runtime.
- A skipped or filtered workflow must not leave the intended required check
  permanently pending.

## 6. Not included

- Deployment, publishing packages, scheduled jobs, or automatic dependency
  updates.
- Running real-model evaluations or using provider credentials in CI.
- Changing repository access or branch rules without the required maintainer
  authorization.

## 7. Questions and client answers

| Question | Client's answer |
|---|---|
| Which Python versions should CI cover? | The project's supported versions, 3.12 and 3.13. |

## 8. Change log

- v1 (2026-12-27): First version based on the mandatory Phase 9 roadmap scope.

## References

- [GitHub Actions workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)
- [setup-uv action](https://github.com/astral-sh/setup-uv)
