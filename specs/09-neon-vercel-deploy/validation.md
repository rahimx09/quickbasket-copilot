# Neon Persistence and Vercel Deployment Validation

**Branch:** `fix/09-postgres-checkpointer-migration`

**Status:** Neon migrations, synthetic seed, and live persistence smoke checks passed; Vercel setup remains blocked on GitHub integration

## Acceptance evidence

| Requirement | Evidence to collect | Result |
|---|---|---|
| Free Neon project in Singapore; no plan changes | Neon project plan/region metadata; no billing-plan operation | Passed: `quickbasket-support-copilot` is Free in `aws-ap-southeast-1`; no existing project or plan was changed |
| Catalog seed and persistent transaction records | Offline seed/store tests; synthetic Neon query results | Passed: migrations applied and reran idempotently; seed reran idempotently; live counts are 25 orders, 20 products, and 42 order items |
| Checkpoints, pending approvals, staff sessions, events survive app recreation | Durable-state adapter tests and live synthetic restart smoke | Passed: checkpoint, approval/session state, and sanitized event survived new database connections/pools; temporary smoke rows were removed |
| Approval projection recovers after a crash between interrupt checkpoint and projection write | Offline fault-injection test plus live synthetic restart smoke | Offline queue/chat/decision and active-lock recovery tests passed; live adapter persistence passed, but full live approval-interrupt recovery was not exercised |
| Existing safety, store, logging, API, and UI contracts remain compatible | Complete offline suite | Passed: 284 tests with dotenv disabled to keep tests isolated from the local database |
| Refund rule recheck, atomic write, unique item-line refund, stable IDs | Focused transaction tests and manual synthetic Neon concurrency smoke | Offline eligibility/sequence tests passed; live eligible-refund rollback preserved both refund rows and identifier counter; concurrent refund smoke not run |
| Vercel app discovery and configuration | Entrypoint test and Vercel preview build/deployment metadata | Entrypoint/config tests passed; Vercel Hobby team verified; GitHub integration is not installed, so project creation/deployment is blocked |
| Free-tier / non-commercial demo boundaries | README and Vercel/Neon plan configuration reviewed | README reviewed; Neon project is Free and in Singapore; Vercel project configuration remains unavailable |
| Secrets and PII remain protected | Redaction tests, Git diff/secret scan, and environment-name-only verification | Redaction tests and `git diff --check` passed; no secret values were read or transferred; no dedicated scanner run |
| Production deployment follows merge/secret-consent gate | Merged primary-branch reference plus explicit secret-transfer approval | Migration correction remains on its feature branch; no deployment or secret transfer performed |

## Offline validation results

| Command | Result |
|---|---|
| `uv run pytest tests/test_logs.py tests/test_persistence.py -q` | Passed: 24 tests |
| `uv run pytest tests/test_api.py tests/test_agent.py tests/test_vercel_entrypoint.py -q` | Passed: 53 tests |
| `uv run pytest tests/test_api.py tests/test_persistence.py -k "checkpointed_interrupt_recovers_missing_approval_projection or empty_recovery_marker_is_cleared_without_interrupt or active_empty_marker_is_retained_until_thread_finishes or recovery_marker_is_idempotent or recovery_marker_survives_active_thread"` | Passed: 8 tests |
| `$env:PYTHON_DOTENV_DISABLED='1'; $env:DATABASE_URL=''; $env:DATABASE_URL_UNPOOLED=''; uv run pytest -q` | Passed: 284 tests |
| `uv lock --check` | Passed |
| `python -m compileall -q copilot scripts app.py` | Passed |
| `git diff --check` | Passed |
| Pylance diagnostics for changed Python files | No diagnostics in all 4 changed Python files |

Live validation used only the dedicated Neon Free project
`quickbasket-support-copilot` in `aws-ap-southeast-1`; its pooled and direct
connection URLs remain only in the ignored local `.env`. The first migration
attempt exposed that `PostgresSaver.setup()` cannot run inside a transaction.
The migration script now uses an autocommit connection while keeping each
application SQL migration in its explicit transaction. The first corrected run
applied migration `001_initial`; a second run reported that application
migrations were already current. Catalog seeding was run twice, and direct
queries confirmed 25 orders, 20 products, and 42 order items.

Vercel account scope is the Hobby team `rahim-dev`. No project is linked to
this repository. Project creation was blocked because Vercel reports that the
GitHub integration must be installed first. No Vercel environment variable,
secret, or deployment was created.

Live persistence smoke checks confirmed that a checkpoint, pending-approval
projection, staff session, and sanitized audit event survived recreated
connections/pools. An eligible synthetic refund operation was deliberately
rolled back; neither its refund row nor identifier-counter increment remained.
All temporary runtime/checkpoint smoke rows were removed afterward. Final live
counts show the seeded catalog intact and empty refunds, tickets, sessions,
approvals, audit events, locks, and checkpoint tables.

An unisolated test run loaded `.env` through the app's dotenv loader and wrote
synthetic API-test records to Neon. Those runtime/checkpoint test rows were
identified, removed, and verified absent. The complete offline suite was then
rerun with `PYTHON_DOTENV_DISABLED=1` and database URL variables blank; all 284
tests passed.

Vercel preview/production commands and results will be added only after the
corresponding deployment has actually run. Production secrets will not be
uploaded without separate, specific approval.

## Constraints and outstanding checks

- No default automated test may require a Neon/Vercel account, network access,
  a `.env` file, or a real model.
- One dedicated Neon Free project was created, migrated, and seeded. No
  existing project, paid plan, paid feature, Vercel deployment, or third-party
  secret transfer was used.
- Full live approval-interrupt recovery, concurrent refund behavior, and
  Vercel preview/production behavior remain unverified. Offline
  approval-projection fault injection and live database persistence/rollback
  smoke checks passed.
- No result is marked passed until there is command output or equivalent
  provider evidence.
