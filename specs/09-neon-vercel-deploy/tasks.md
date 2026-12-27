# Tasks: Neon Persistence and Vercel Deployment

- Plan: `specs/09-neon-vercel-deploy/plan.md`

> Write tests before implementation. Complete one task at a time. Do not mark
> an implementation task done until its check passes.

- [x] 1 (DEP-1..DEP-15): Prepare and commit the approved feature specification, plan, task list, and validation baseline | Files: `specs/09-neon-vercel-deploy/`, `specs/plan.md`, `specs/roadmap.md`, `specs/tech_stack.md`, `specs/README.md`, `CLIENT-BRIEF.md`, `TECH-REQUIREMENTS.md` | Done when: documentation is reviewed and committed on `feature/09-neon-vercel-deploy` before feature code.
- [x] 2 (DEP-1, DEP-9, DEP-10): Create migration and idempotent synthetic-catalog seed specifications/tests | Files: `tests/test_persistence.py`, `migrations/`, `scripts/` | Done when: schema and seed behavior are covered without live services.
- [x] 3 (DEP-2, DEP-5, DEP-6): Implement the Postgres-backed store and transaction-safe refund/ticket IDs | Files: `copilot/persistence.py`, `tests/test_persistence.py` | Done when: safe projections, exact store results, eligibility rechecks, and identifier behavior pass offline; Neon concurrency remains part of live verification.
- [ ] 4 (DEP-3, DEP-7): Implement durable graph checkpoints and pending-approval persistence | Files: `copilot/api.py`, `copilot/agent.py`, `tests/test_api.py` | Done when: a recreated app resumes a synthetic thread and pending approval without exposing unmasked content; validate against Neon before completion.
- [ ] 4a (DEP-3e): Recover a checkpointed approval when its projection write is interrupted | Files: `copilot/api.py`, `copilot/persistence.py`, `tests/test_api.py`, `tests/test_persistence.py` | Done when: an offline crash-recovery test proves a marked checkpoint interrupt restores the approval queue and resumes only after one valid staff decision; a marker without an interrupt is cleared.
- [x] 5 (DEP-3, DEP-7, DEP-8): Implement persistent staff sessions and sanitized durable event logging | Files: `copilot/persistence.py`, `copilot/api.py`, `copilot/agent.py`, `copilot/logs.py`, focused tests | Done when: state adapters and log summaries survive adapter recreation in offline tests while keeping current auth/log contracts.
- [x] 6 (DEP-4, DEP-9, DEP-10): Add explicit migrations, seed command, and environment documentation | Files: `scripts/`, `migrations/`, `.env.example`, tests | Done when: migration/seed helpers are safe to re-run, direct/runtime connection roles are distinct, and failures are explicit.
- [x] 7 (DEP-11, DEP-12, DEP-13): Add Vercel entrypoint/config and public-demo disclosure | Files: `app.py`, `vercel.json`, `README.md`, `tests/test_vercel_entrypoint.py` | Done when: offline app discovery/import checks pass, region is configured, and no paid observability is enabled.
- [ ] 8 (DEP-4..DEP-15): Run offline regression tests and live synthetic Neon verification | Files: `specs/09-neon-vercel-deploy/validation.md` | Done when: tests and database smoke evidence are recorded truthfully; no secrets are logged.
- [ ] Last (DEP-11..DEP-15): Review complete diff, commit implementation, push feature branch, and pause for the user's PR merge gate | Files: all intended feature files | Done when: checks pass, no secret/runtime artifact is included, and production deployment is held until merge and explicit secret-transfer approval.
