# Neon Persistence and Vercel Deployment Validation

**Branch:** `fix/09-approval-recovery` (correction to merged PR #10)

**Status:** Offline recovery correction passed; Neon and Vercel verification pending

## Acceptance evidence

| Requirement | Evidence to collect | Result |
|---|---|---|
| Free Neon project in Singapore; no plan changes | Neon project plan/region metadata; no billing-plan operation | Not run |
| Catalog seed and persistent transaction records | Offline seed/store tests; synthetic Neon query results | Offline unit tests passed; Neon smoke not run |
| Checkpoints, pending approvals, staff sessions, events survive app recreation | Durable-state adapter tests and live synthetic restart smoke | Approval/session/event adapters tested offline; Postgres checkpoint/restart smoke not run |
| Approval projection recovers after a crash between interrupt checkpoint and projection write | Offline fault-injection test plus live synthetic restart smoke | Offline queue/chat/decision and active-lock recovery tests passed; live smoke not run |
| Existing safety, store, logging, API, and UI contracts remain compatible | Complete offline suite | Passed: 283 tests |
| Refund rule recheck, atomic write, unique item-line refund, stable IDs | Focused transaction tests and manual synthetic Neon concurrency smoke | Offline eligibility/sequence tests passed; database concurrency not run |
| Vercel app discovery and configuration | Entrypoint test and Vercel preview build/deployment metadata | Entrypoint/config tests passed; preview not run |
| Free-tier / non-commercial demo boundaries | README and Vercel/Neon plan configuration reviewed | README reviewed; provider plan/region not verified |
| Secrets and PII remain protected | Redaction tests, Git diff/secret scan, and environment-name-only verification | Redaction tests and `git diff --check` passed; no secret values were read or transferred; no dedicated scanner run |
| Production deployment follows merge/secret-consent gate | Merged primary-branch reference plus explicit secret-transfer approval | Not run |

## Offline validation results

| Command | Result |
|---|---|
| `uv run pytest tests/test_logs.py tests/test_persistence.py -q` | Passed: 24 tests |
| `uv run pytest tests/test_api.py tests/test_agent.py tests/test_vercel_entrypoint.py -q` | Passed: 53 tests |
| `uv run pytest tests/test_api.py tests/test_persistence.py -k "checkpointed_interrupt_recovers_missing_approval_projection or empty_recovery_marker_is_cleared_without_interrupt or active_empty_marker_is_retained_until_thread_finishes or recovery_marker_is_idempotent or recovery_marker_survives_active_thread"` | Passed: 8 tests |
| `uv run pytest -q` | Passed: 283 tests |
| `uv lock --check` | Passed |
| `python -m compileall -q copilot scripts app.py` | Passed |
| `git diff --check` | Passed |
| Pylance diagnostics for changed Python files | No diagnostics in all 4 changed Python files |

Live validation (synthetic data only; never print connection strings) has not
run:

```powershell
uv run python -m scripts.migrate_database
uv run python -m scripts.seed_database
```

Vercel preview/production commands and results will be added only after the
corresponding deployment has actually run. Production secrets will not be
uploaded without separate, specific approval.

## Constraints and outstanding checks

- No default automated test may require a Neon/Vercel account, network access,
  a `.env` file, or a real model.
- No Neon project, live migration/seed, deployment, plan change, paid feature,
  or secret transfer has happened.
- Live Neon checkpoint recovery, transaction/concurrency behavior, and Vercel
  preview/production behavior remain unverified. The approval projection
  recovery path is covered by offline fault-injection tests; live Neon restart
  and concurrency checks remain outstanding.
- No result is marked passed until there is command output or equivalent
  provider evidence.
