# Validation: Project Setup and AI Working Rules

- **Feature:** Project setup
- **Branch:** `setup/project`
- **Specification:** `specs/setup-project/specs.md`
- **Status:** Not run — documentation prepared before implementation

This checklist is the validation record for S1-S7 and the setup acceptance criteria. Fill in the result for each command during implementation; do not report unrun checks as passing.

## 1. Documentation and scope checks

- [ ] `AGENTS.md` has no remaining “Write here” placeholders.
- [ ] Sections 4-12 contain at least 15 short working rules in total.
- [ ] Section 13 is unchanged from its original contract.
- [ ] The feature branch is `setup/project`.
- [ ] `specs/setup-project/` contains only the setup spec, plan, and this validation record before implementation begins.
- [ ] No store, agent, guardrail, triage, API, frontend, or eval-runner feature code is included.

**Result/notes:** Not run.

## 2. Package and environment checks

Run from the project root after setup implementation:

```powershell
uv sync
uv run python --version
uv run pytest
```

- [ ] The selected interpreter is Python 3.12 or 3.13.
- [ ] Dependency installation succeeds from `pyproject.toml` and `uv.lock`.
- [ ] `copilot/` imports from the repository root.
- [ ] Required project directories are present.
- [ ] `.env.example` contains setting names but no credential values.
- [ ] `.env`, `.venv/`, caches, and runtime logs are ignored.

**Result/notes:** Not run.

## 3. Automated setup tests

Expected minimum: three S7 tests; the plan adds focused configuration/fake-model cases.

- [ ] Data file test loads exactly 25 orders and 20 products.
- [ ] Fake-model test runs `create_agent` and verifies a scripted tool call.
- [ ] Environment test verifies `MODEL`, `STORE_TODAY`, and request-limit configuration without reading the developer's `.env`.
- [ ] Missing-key test raises a concise, actionable configuration error.
- [ ] Missing-model test raises a concise, actionable configuration error.
- [ ] Fake model records messages and supports text/tool-call scripts.
- [ ] Fake model supports scripted structured output for future triage tests.
- [ ] `uv run pytest` passes with network unavailable and no `GOOGLE_API_KEY`.

**Result/notes:** Not run.

## 4. Manual model configuration check

This check requires the user's local `.env` and network. Do not display, log, or paste the API key.

```powershell
uv run python -m copilot.config
```

- [ ] A configured Gemini model returns one reply.
- [ ] With the key temporarily absent in the local environment, the command exits with a clear configuration message rather than a long traceback.
- [ ] The original local key is restored and remains ignored by Git.
- [ ] The configured model and request-rate limit come from environment settings; no explicit temperature override is present.

**Result/notes:** Not run.

## 5. Pre-commit and repository checks

```powershell
git status --short
git diff --check
git diff --cached --name-only
git status --short --branch
```

- [ ] Review the complete staged diff and confirm it contains only setup documentation, `AGENTS.md`, package/configuration scaffolding, fake-model support, and setup tests.
- [ ] `.env`, any key, `.venv/`, runtime logs, and generated caches are absent from the staged list.
- [ ] `QuickBasket-Assignment.pdf` remains excluded from the public repository.
- [ ] No feature implementation has been introduced before this setup work is reviewed.
- [ ] The work is committed on `setup/project`, pushed, and opened as a PR; include exact test output in the PR description.

**Result/notes:** Not run.

## 6. Final status

| Check | Status | Evidence |
|---|---|---|
| Documentation and scope | Not run | — |
| Dependency/package setup | Not run | — |
| Offline setup tests | Not run | — |
| Manual model check | Not run | — |
| Secret/scope review | Not run | — |
| PR checks | Not run | — |

**Phase 1 setup acceptance:** Not complete until all required checks are recorded as passing and the setup PR is reviewed and merged.
