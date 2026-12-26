# Validation: Project Setup and AI Working Rules

- **Feature:** Project setup
- **Branch:** `setup/project`
- **Specification:** `specs/setup-project/specs.md`
- **Status:** Local setup and test checks passed; repository review/push remain

This checklist is the validation record for S1-S7 and the setup acceptance criteria. Results below reflect commands actually run; do not report unrun checks as passing.

## 1. Documentation and scope checks

- [x] `AGENTS.md` has no remaining “Write here” placeholders.
- [x] Sections 4-12 contain at least 15 short working rules in total (30 counted).
- [x] Section 13 is unchanged from its original contract.
- [x] The feature branch is `setup/project`.
- [x] `specs/setup-project/` contains the setup spec, plan, and this validation record.
- [x] No store, agent, guardrail, triage, API, frontend, or eval-runner feature code is included.

**Result/notes:** Passed. Contract section 13 compared against `origin/main`; no placeholders found.

## 2. Package and environment checks

Run from the project root after setup implementation:

```powershell
uv sync
uv run python --version
uv run pytest
```

- [x] The selected interpreter is Python 3.12 or 3.13.
- [x] Dependency installation succeeds from `pyproject.toml` and `uv.lock`.
- [x] `copilot/` imports from the repository root.
- [x] Required source/data/spec directories are present; `logs/` is runtime-created.
- [x] `.env.example` contains setting names but no credential values.
- [x] `.env`, `.venv/`, caches, and runtime logs are ignored.

**Result/notes:** `uv sync --locked` passed; `uv run python --version` reported Python 3.13.18.

## 3. Automated setup tests

Expected minimum: three S7 tests; the plan adds focused configuration/fake-model cases.

- [x] Data file test loads exactly 25 orders and 20 products.
- [x] Fake-model test runs `create_agent` and verifies a scripted tool call.
- [x] Environment test verifies `MODEL`, `STORE_TODAY`, and request-limit configuration without reading the developer's `.env`.
- [x] Missing-key test raises a concise, actionable configuration error.
- [x] Missing-model test raises a concise, actionable configuration error.
- [x] Fake model records messages and supports text/tool-call scripts.
- [x] Fake model supports scripted structured output for future triage tests.
- [x] `uv run pytest` passes with no API key in the process environment; tests do not call the real model.

**Result/notes:** 10 tests passed. Pylance workspace diagnostics returned no items. The user's `.env` was not changed.

## 4. Manual model configuration check

This check requires the user's local `.env` and network. Do not display, log, or paste the API key.

```powershell
uv run python -m copilot.config
```

- [x] A configured Gemini model returns one reply.
- [x] The missing-key path prints a clear configuration message without a traceback (covered by an offline `main()` test).
- [x] The local `.env` was not modified and remains ignored by Git.
- [x] The configured model and request-rate limit come from environment settings; no explicit temperature override is present.

**Result/notes:** `uv run python -m copilot.config` returned plain reply text. Missing-key behavior was tested without editing the key file.

## 5. Pre-commit and repository checks

```powershell
git status --short
git diff --check
git diff --cached --name-only
git status --short --branch
```

- [ ] Review the complete staged diff and confirm it contains only setup documentation, `AGENTS.md`, package/configuration scaffolding, fake-model support, and setup tests.
- [ ] `.env`, any key, `.venv/`, runtime logs, and generated caches are absent from the staged list.
- [x] `QuickBasket-Assignment.pdf` remains excluded from the public repository.
- [x] No feature implementation has been introduced before this setup work is reviewed.
- [ ] The implementation is committed on `setup/project`, pushed, and opened as a PR; include exact test output in the PR description.

**Result/notes:** Final staged-diff and repository checks remain.

## 6. Final status

| Check | Status | Evidence |
|---|---|---|
| Documentation and scope | Passed | Section 13 unchanged; 30 working rules; no placeholders. |
| Dependency/package setup | Passed | `uv sync --locked`; Python 3.13.18. |
| Offline setup tests | Passed | 10 passed; no real-model calls. |
| Manual model check | Passed | Configured check returned plain reply text. |
| Secret/scope review | Not run | — |
| PR checks | Not run | — |

**Phase 1 setup acceptance:** Local setup criteria pass. Completion still requires staged-diff review, commit, push, and pull-request checks/review.
