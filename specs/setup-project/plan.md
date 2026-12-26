# Plan: Project Setup and AI Working Rules

- **Spec:** `specs/setup-project/specs.md`
- **Branch:** `setup/project`
- **Status:** Planned

> This plan covers project setup only. Do not implement store/chat/guardrail features in this phase.

## 1. Approach

Use `uv` to create a root-level Python project and lock compatible dependencies for Python 3.12/3.13. Complete `AGENTS.md` from the existing template while preserving contract section 13 exactly. Add configuration and test support only for setup requirements S1-S7, including the injected-model boundary and offline fake model. Write setup tests before setup implementation; keep all feature behavior for its own later spec.

## 2. Files

| File | New or changed | What it does |
|---|---|---|
| `AGENTS.md` | Changed | Replaces template placeholders with project workflow and safety rules; section 13 remains unchanged. |
| `pyproject.toml` | New/updated | Declares Python range, package metadata, dependencies, and pytest configuration. |
| `uv.lock` | New/updated | Pins the resolved dependency graph for reproducible installs. |
| `.gitignore` | Verify/update only if needed | Excludes `.env`, `.venv/`, Python caches, pytest cache, and runtime logs while retaining `.env.example`. |
| `.env.example` | Verify/update only if needed | Documents required settings without credentials. Never copy a real `.env` value into it. |
| `copilot/__init__.py` | New | Makes the root-level `copilot/` directory an importable package. |
| `copilot/config.py` | New | Implements `get_model()` and `store_today()` as the only real-model factory/configuration module. |
| `tests/__init__.py` | New if needed | Supports stable imports for shared test helpers. |
| `tests/fakes.py` | New | Provides a scripted, tool-bindable offline chat model and structured-output test support. |
| `tests/test_setup.py` | New | Covers data loading, fake-model agent/tool interaction, environment settings, and configuration errors. |
| `evals/__init__.py` | New if needed | Makes `evals` importable for the later runner; no eval runner is built in this phase. |
| `logs/` | Directory placeholder only if needed | Runtime destination; generated logs remain ignored and are not committed. |
| `specs/setup-project/specs.md` | New | Defines setup scope and acceptance criteria. |
| `specs/setup-project/plan.md` | New | Defines this implementation approach. |
| `specs/setup-project/validation.md` | New | Records the validation checklist and commands. |

Do not modify the supplied client brief, technical requirements, synthetic data, existing feature templates, or README beyond a directly necessary setup command correction approved in review. Do not create feature modules in this phase.

## 3. Data and settings

Read configuration from environment variables / local `.env`:

| Name | Setup use |
|---|---|
| `GOOGLE_API_KEY` | Authentication for the manual model check only; never printed or logged. |
| `MODEL` | Exact `google_genai:` model identifier for `get_model()`. |
| `STORE_TODAY` | Date text returned by `store_today()`; project value `2026-12-21`. |
| `REQUESTS_PER_MINUTE` | Upper bound for the in-memory model request limiter. |

Tests create their own temporary environment values using pytest monkeypatching. The fake model's scripted replies and captured messages live inside the test fixture/model instance, not in module-level mutable state. No user data or API key is fixture data.

## 4. Interfaces to preserve

| Name | Input | Output | Rules |
|---|---|---|---|
| `get_model()` | Environment configuration | Configured LangChain chat model | S4; retry and rate limit; clear configuration errors; no explicit temperature. |
| `store_today()` | Environment configuration | Date text | S4; return configured date text. |
| Fake model class/API | Scripted responses/tool calls | LangChain-compatible model behavior | S6; `bind_tools`, message capture, deterministic offline runs, scripted structured output. |
| Setup tests | Fixtures/environment | Pass/fail | S7; cover 25 orders, 20 products, fake agent tool call, and environment settings. |

Use the exact configuration function names. Do not create a model in any future feature module; later agent/triage functions receive a model argument.

## 5. Implementation sequence

1. Review this folder, `AGENTS.md`, and `TECH-REQUIREMENTS.md` S1-S7; resolve any discrepancy in documentation before coding.
2. Complete `AGENTS.md` and verify section 13 against the original before and after the edit.
3. Declare the selected Python range, dependencies, package layout, and pytest settings with `uv`; resolve and commit the lock file.
4. Add the root `copilot` package and implement only the two setup functions in `copilot/config.py`.
5. Implement the fake model in `tests/fakes.py`, using LangChain-compatible interfaces and per-instance scripted state.
6. Write `tests/test_setup.py` first and verify the expected failures before making setup tests green.
7. Run all tests offline; run the model check manually using local configuration; verify missing-key/model messages without printing credentials.
8. Inspect the staged file list and diff; commit setup work and open the `setup/project` PR. Do not merge until checks pass.

## 6. Test plan

| Test name | Checks criterion | Test file |
|---|---|---|
| `test_S7_data_files_load_with_expected_counts` | AC-01, AC-02, AC-09 | `tests/test_setup.py` |
| `test_S6_fake_model_calls_a_tool_inside_agent` | AC-07, AC-09 | `tests/test_setup.py` |
| `test_S3_settings_are_read_from_environment` | AC-03, AC-05, AC-09 | `tests/test_setup.py` |
| `test_S4_missing_google_key_has_clear_error` | AC-04 | `tests/test_setup.py` |
| `test_S4_missing_model_has_clear_error` | AC-04 | `tests/test_setup.py` |
| `test_S4_model_configuration_has_rate_limit_and_no_temperature_override` | AC-04 | `tests/test_setup.py` |
| `test_S6_fake_model_records_messages_and_scripts_text` | AC-07, AC-09 | `tests/test_setup.py` |
| `test_S6_fake_model_supports_scripted_structured_output` | AC-08 | `tests/test_setup.py` |
| `test_S5_missing_model_configuration_prints_a_clear_error` | AC-06 | `tests/test_setup.py` |
| `test_AGENTS_template_is_complete_and_contract_section_is_preserved` | AC-10 | Manual review/checklist |
| `test_setup_commit_excludes_secrets_and_feature_code` | AC-11, AC-12 | Staged-diff review |

Tests requiring a real model are not added. The setup suite and CI must run without the developer's `.env`.

## 7. Risks

- **LangChain fake-model interface changes:** pin compatible LangChain 1.x versions in `uv.lock`; validate `bind_tools` and `create_agent` behavior with a real test-agent tool call.
- **Model check accidentally runs in pytest:** keep it behind `python -m copilot.config`; ensure tests inject the fake and never call `get_model()` for network work.
- **Secret leakage:** stage explicit setup files, verify `.env` remains ignored and absent from the staged file list, and never print or copy key values.
- **Python version mismatch:** use Python 3.13 for local/CI validation while declaring the supported 3.12-3.13 range.
- **Scope creep into feature code:** reject `store.py`, `agent.py`, safety middleware, API, frontend, or eval-runner implementation in this setup PR.
