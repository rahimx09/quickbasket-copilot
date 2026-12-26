# Phase 5 — Ticket triage validation

**Branch:** `bonus/triage`
**Status:** Planned

## Acceptance checks

| Check | Required evidence | Result |
| --- | --- | --- |
| Structured output | Exactly six fields; allowed category, priority, and language values; order ID canonical or `null` | Pending |
| Model boundary | One injected structured-output call; message is masked before invocation | Pending |
| Order ID | Message ID overrides model omission/misread; first of multiple IDs wins; model ID is normalized if the message has none | Pending |
| Safety escalation | All R21 terms are case-insensitive whole words; matching sets urgent and human handling; near-miss substrings do not match | Pending |
| Legal/public escalation | All R22 terms/phrase set human handling and at least high priority; urgent remains urgent | Pending |
| Summary | One line, at most 120 characters, with PII masked | Pending |
| CLI | `triage` prints a JSON object with the six fields; `chat` and `logs` remain unchanged | Pending |
| Evaluation | Offline evaluator tests pass; configured-model triage category score is at least 9/12 | Pending |
| Regression | Full pytest suite and Pylance diagnostics pass | Pending |

## Commands

Run from the project root:

```powershell
uv run pytest tests/test_triage.py tests/test_evals.py
uv run pytest
uv run python -m copilot.cli triage "Where is order QB-1001?"
uv run python -m evals.run_evals
```

Use the repository's available Pylance workspace diagnostics for Python
changes. The CLI smoke check and configured-model evaluation require the
project's local environment; tests must remain offline.

## Evidence

- Targeted tests: pending implementation.
- Full tests: pending implementation.
- Pylance diagnostics: pending implementation.
- CLI smoke check: pending implementation.
- Configured-model evaluation: pending implementation.
