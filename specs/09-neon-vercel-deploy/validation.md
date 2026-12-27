# Neon Persistence and Vercel Deployment Validation

**Branch:** `feature/09-neon-vercel-deploy`

**Status:** Specification phase; implementation and deployment checks not run

## Acceptance evidence

| Requirement | Evidence to collect | Result |
|---|---|---|
| Free Neon project in Singapore; no plan changes | Neon project plan/region metadata; no billing-plan operation | Not run |
| Catalog seed and persistent transaction records | Offline persistence tests plus synthetic Neon query results | Not run |
| Checkpoints, pending approvals, staff sessions, events survive app recreation | Focused offline API tests and live synthetic restart smoke | Not run |
| Existing safety, store, logging, API, and UI contracts remain compatible | Existing focused tests and complete offline suite | Not run |
| Refund rule recheck, atomic write, unique item-line refund, stable IDs | Focused transaction tests and manual synthetic Neon smoke | Not run |
| Vercel app discovery and configuration | Entrypoint test and Vercel preview build/deployment metadata | Not run |
| Free-tier / non-commercial demo boundaries | README and Vercel/Neon plan configuration reviewed | Not run |
| Secrets and PII remain protected | Redaction tests, Git diff/secret scan, and environment-name-only verification | Not run |
| Production deployment follows merge/secret-consent gate | Merged primary-branch reference plus explicit secret-transfer approval | Not run |

## Commands

Planned offline validation:

```powershell
uv run pytest tests/test_persistence.py tests/test_api.py tests/test_store.py
uv run pytest
uv lock --check
uv run python -m py_compile copilot\persistence.py copilot\api.py copilot\agent.py app.py
git diff --check
```

Planned live validation (synthetic data only; never print connection strings):

```powershell
uv run python -m scripts.migrate_database
uv run python -m scripts.seed_database
```

Vercel preview/production commands and results will be added only after the
corresponding deployment has actually run. Production secrets will not be
uploaded without separate, specific approval.

## Constraints

- No default automated test may require a Neon/Vercel account, network access,
  a `.env` file, or a real model.
- No migration, seed, deployment, plan change, paid feature, or secret
  transfer has happened in the specification phase.
- No result is marked passed until there is command output or equivalent
  provider evidence.
