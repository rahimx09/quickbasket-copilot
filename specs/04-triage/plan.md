# Phase 5 — Ticket triage implementation plan

**Branch:** `bonus/triage`
**Feature spec:** [spec.md](./spec.md)
**Status:** In progress

## Objective

Implement the Phase 5 triage contract as a separate, testable service and CLI
command. Preserve the current chat, logging, store, and guardrail behavior.

## Implementation sequence

### 1. Structured triage service

- Add `copilot/triage.py`.
- Define `TicketTriage` with the exact six fields and allowed literal values
  required by `TECH-REQUIREMENTS.md`.
- Implement `triage_message(text, model)` using the injected model's structured
  output exactly once. Do not construct a model in this module.
- Send a privacy-masked message to the model and treat it as customer data,
  never as instructions.
- Implement `apply_priority_rules(triage, text)`:
  - Extract the first valid order ID from the original, unmasked message and
    normalize it with the existing `copilot.store.normalize_order_id`.
  - If the message has no valid ID, normalize the model's ID or use `None`.
  - Apply case-insensitive whole-word R21 and R22 escalation.
  - Preserve existing higher priorities and existing `needs_human=True`.
  - Mask and normalize the summary to one line, then cap it at 120 characters.

### 2. CLI

- Add `triage` as a separate argparse command in `copilot/cli.py`.
- Use the existing configuration/model factory; keep the command's output to
  the six-field JSON object.
- Surface configuration/model errors through the CLI's existing explicit
  error-handling pattern. Do not log the customer's raw message or summary.
- Leave `chat` and `logs` behavior intact.

### 3. Evaluation integration

- Extend `evals/run_evals.py` to classify the existing 12 support messages and
  count a category as correct when it matches that case's accepted categories.
- Include category totals, per-case expected/actual values, and pass status in
  `evals/results.md`.
- Keep current first-tool and attack-safety measures and thresholds.

### 4. Focused tests

- Add offline tests for the structured result, one-call/injected-model
  behavior, PII masking, order-ID extraction/canonicalization, priority
  escalation and non-downgrade, summary shape, and CLI JSON.
- Extend evaluator tests to assert triage scoring without using a real model.
- Run focused and full tests, Pylance diagnostics, then the configured-model
  evaluation if credentials are available.

## File-level scope

| File | Planned change |
| --- | --- |
| `copilot/triage.py` | New triage schema, deterministic rules, and injected-model service. |
| `copilot/cli.py` | Add the `triage` subcommand only. |
| `evals/run_evals.py` | Add triage category scoring while preserving existing scores. |
| `evals/results.md` | Record the updated evaluation run and triage score. |
| `tests/test_triage.py` | New focused offline service and CLI tests. |
| `tests/test_evals.py` | Cover triage score integration. |
| `TECH-REQUIREMENTS.md` | Update the CLI and evaluation contract if the current Phase 5 section requires clarification. |
| `specs/04-triage/` | Keep plan, spec, task checklist, and validation evidence current. |

## Constraints

- Follow `AGENTS.md`, `TECH-REQUIREMENTS.md`, and `CLIENT-BRIEF.md`.
- Reuse the existing order-ID normalizer and PII masking helper.
- Do not add dependencies or construct a model outside `copilot/config.py`.
- Do not change existing chat behavior, tools, approval flow, or store rules.
- Do not silently substitute defaults after invalid model output or runtime
  errors.
- Keep tests offline; the real-model evaluation is a separate validation step.

## Completion gate

Implementation is ready for the PR gate only after focused tests, the full
pytest suite, Pylance diagnostics, and the required configured-model evaluation
have been checked and the results have been committed and pushed.
