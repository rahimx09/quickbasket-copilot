# Phase 5 — Ticket triage validation

**Branch:** `bonus/triage`
**Status:** Planned

## Acceptance checks

| Check | Required evidence | Result |
| --- | --- | --- |
| Structured output | Exactly six fields; allowed category, priority, and language values; order ID canonical or `null` | Passed: covered by offline triage tests |
| Model boundary | One injected structured-output call; message is masked before invocation | Passed: fake model records one invocation with masked input |
| Order ID | Message ID overrides model omission/misread; first of multiple IDs wins; model ID is normalized if the message has none | Passed: offline rule tests |
| Safety escalation | All R21 terms are case-insensitive whole words; matching sets urgent and human handling; near-miss substrings do not match | Passed: every listed term and near-miss tested |
| Legal/public escalation | All R22 terms/phrase set human handling and at least high priority; urgent remains urgent | Passed: every listed term/phrase, whole-word near-miss, and urgent preservation tested |
| Summary | One line, at most 120 characters, with PII masked | Passed: offline summary test |
| CLI | `triage` prints a JSON object with the six fields; `chat` and `logs` remain unchanged | Passed: fake-model CLI test and existing regression suite |
| Evaluation | Offline evaluator tests pass; configured-model triage category score is at least 9/12 | Passed conservatively: 10 known-correct cases; E12 counted incorrect after provider timeout, giving at least 10/12 |
| Regression | Full pytest suite and Pylance diagnostics pass | Passed: 220 tests; no Pylance diagnostics in changed Python files |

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

- Targeted tests: 50 passed.
- Full tests: 220 passed.
- Pylance diagnostics: no diagnostics in changed Python files.
- CLI smoke check: verified through the offline fake-model CLI test.
- Configured-model evaluation: combined run timed out at E10; a triage-only follow-up completed E10 and E11 before E12 timed out. Ten of 11 completed categories matched; counting E12 as incorrect gives a conservative 10/12, above the 9/12 target. Details are in `evals/results.md`.
