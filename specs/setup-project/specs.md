# Specification: Project Setup and AI Working Rules

- **Feature:** Project setup
- **Branch:** `setup/project`
- **Status:** Draft
- **Source of truth:** `TECH-REQUIREMENTS.md` S1-S7 and `AGENTS.md` contract; the client brief supplies project context.
- **Scope note:** This is a setup specification, not a feature specification. Store tools, support chat, guardrails, triage, API, and frontend are outside this phase.

## 1. Goal

Prepare a reproducible Python project foundation and complete the repository's AI working rules so later features can be built in the required spec-first, test-first sequence. Setup tests must be deterministic and must not require a Gemini key or network access.

## 2. Requirements

### S1 — Runtime and dependencies

The project uses Python 3.12 or 3.13 and `uv`. The root contains `pyproject.toml` and the committed `uv.lock`. Runtime dependencies include `langchain` 1.x (1.7 or newer), `langgraph`, `langchain-google-genai`, and `python-dotenv`; `pytest` is a development dependency.

### S2 — Package layout

The importable `copilot/` package is at repository root, not under `src/`. The repository includes the required `tests/`, `evals/`, `data/`, `specs/`, `.github/`, and `logs/` locations. Runtime logs are generated locally and excluded from Git.

### S3 — Environment configuration and secrets

Settings are read from `.env`. `.env.example` documents the setting names without secret values. `.env` is ignored and must not be staged or committed. The required settings are `GOOGLE_API_KEY`, `MODEL`, `STORE_TODAY`, and `REQUESTS_PER_MINUTE`. Use only the `GOOGLE_API_KEY` name for the Google credential.

### S4 — Model and store-date configuration

`copilot/config.py` exposes:

- `get_model()`: returns the configured Gemini chat model with a few retries and an in-memory rate limiter constrained by `REQUESTS_PER_MINUTE`. The model comes from `MODEL`. Do not set temperature explicitly. Missing key or model configuration produces a clear, concise error.
- `store_today()`: returns the configured store date as text, using `STORE_TODAY` (the supplied project value is `2026-12-21`).

Only `copilot/config.py` constructs the real model. Other application code will receive the model through dependency injection.

### S5 — Manual model check

Running `uv run python -m copilot.config` makes one real model call and prints the reply. This command is a manual check that requires a locally configured key and network; it is not part of automated tests or CI.

### S6 — Offline fake chat model

`tests/fakes.py` provides a fake chat model that:

- returns scripted text responses and scripted tool calls with names and inputs;
- records each list of messages received;
- supports `bind_tools` and works with LangChain 1.x `create_agent`;
- makes no network calls; and
- supports scripted structured-output objects for the later triage feature.

### S7 — Setup test coverage

At least three setup tests verify:

1. The supplied data files load and contain 25 orders and 20 products.
2. The fake model works in a `create_agent` run that calls a test tool.
3. Settings are read from the environment.

All setup tests run without `.env`, a real model, or network access. Tests use temporary paths for files they create.

### AI working rules — `AGENTS.md`

Complete all template sections without leaving “Write here” placeholders. Describe the project, technology/folders, four canonical commands, and concise workflow/code/LangChain/guardrail/logging/testing/Git/safety/done rules. Sections 4-12 contain at least 15 short rules in total. Section 13 remains exactly unchanged. Keep feature-specific business behavior in feature specs rather than adding it to the general working rules.

## 3. Acceptance criteria

- **AC-01:** A clean environment can install the pinned project dependencies using `uv sync`; the project targets Python 3.12 or 3.13.
- **AC-02:** `copilot/` is importable from the repository root and the required project directories exist.
- **AC-03:** `.env.example` contains setting names but no secret; `.env` and runtime logs are ignored by Git.
- **AC-04:** `get_model()` reads `MODEL`, `GOOGLE_API_KEY`, and `REQUESTS_PER_MINUTE`; missing key/model fails with a clear error and no explicit temperature is configured.
- **AC-05:** `store_today()` returns the configured store date as text.
- **AC-06:** The explicit model check makes one configured real-model call and prints its reply; it is a manual command and is excluded from pytest/CI.
- **AC-07:** The fake model scripts text and tool calls, records received messages, binds tools, works with `create_agent`, and performs no network calls.
- **AC-08:** The fake-model test double supports scripted structured output for the later triage work.
- **AC-09:** The setup suite contains at least the three S7 tests and passes without a key, network, or `.env`.
- **AC-10:** `AGENTS.md` has no unfilled placeholders, contains at least 15 concise working rules across sections 4-12, and its section 13 is unchanged.
- **AC-11:** The setup commit includes only setup documentation, working rules, package/configuration scaffolding, fake-model support, and setup tests; no feature implementation is introduced.
- **AC-12:** No `.env`, credential, `.venv`, runtime log, or real personal data is committed.

## 4. Out of scope for this phase

- S8 GitHub Actions workflow, which is delivered in its dedicated roadmap phase.
- Store behavior, customer-facing support agent, tools, guardrails, eval runner, triage command, FastAPI endpoints, frontend, and RAG implementation.
- Changing `CLIENT-BRIEF.md`, `TECH-REQUIREMENTS.md`, supplied data, tool contracts, or business rules.
- Real payments, messaging integrations, persistent ticket/refund storage, or paid services.

## 5. Dependencies and assumptions

- Work is performed on `setup/project`, branched from the clean `main`.
- `TECH-REQUIREMENTS.md` remains authoritative for names, signatures, dependency constraints, and commands.
- The local `.env` is private and ignored. Its values are never copied into tests, logs, documentation, or commits.
- Feature implementation begins only after this setup documentation has been reviewed and committed.
