# Plan: Neon Persistence and Vercel Deployment

- Spec: `specs/09-neon-vercel-deploy/spec.md`

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to
> the spec first.

## 1. Approach

Preserve the current local/offline implementation as the default. Add a
Postgres-backed store and state adapters selected by database configuration
in the API deployment. Keep `Store`'s existing constructor and method
contracts unchanged for current callers and tests.

Use explicit, versioned SQL migrations and a separate idempotent seed
operation for the synthetic JSON catalog. Run both against the direct Neon
connection before deploying. Runtime requests use the pooled connection.
Use LangGraph's Postgres checkpointer for chat and guardrail state; persist
approval projections, hashed staff sessions, and sanitized event records in
Postgres as well. Before each graph turn, persist a per-thread recovery marker.
If an interrupted checkpoint exists but its approval projection is missing,
reconcile the empty marker for that thread from the checkpoint's interrupt
state before chat, queue display, or a staff decision. Do not clear a marker
while its thread lock is active; clear it after the lock ends if the
checkpoint has no pending interrupt. Serialize same-thread chat/approval
operations with database-backed coordination, and enforce refund uniqueness
transactionally.

Make the FastAPI application discoverable from a top-level Vercel entrypoint.
Do not run schema changes or seed data during import/build. Set one function
region near the Neon Singapore project. Keep the current frontend/API same
origin and preserve existing injected test dependencies.

## 2. Files

| File | New or changed | What it does |
|---|---|---|
| `copilot/persistence.py` | New | Own Postgres connection/pool setup, migrations, and persistent store/session/approval/event adapters, including per-thread recovery markers, with explicit resource ownership. |
| `copilot/store.py` | Changed | Preserve the current in-memory `Store` contract; add or expose the shared store protocol needed by the database-backed implementation without changing existing outputs. |
| `copilot/api.py` | Changed | Select persistent components in configured deployment mode; retain dependency injection for offline tests; persist sessions/approvals/events, mark active turns before graph execution, and recover approval projections from checkpoint interrupts. |
| `copilot/agent.py` | Changed | Accept the Postgres checkpointer and durable event writer through the existing construction boundary; preserve the five tools and middleware behavior. |
| `copilot/logs.py` | Changed | Preserve `log_event`/`summarize_logs` contracts and JSONL schema; support durable event persistence without bypassing recursive redaction. |
| `migrations/001_initial.sql` | New | Create normalized catalog and transaction tables, counters/constraints, staff sessions, pending approvals, and event records. |
| `scripts/migrate_database.py` | New | Apply versioned SQL migrations using `DATABASE_URL_UNPOOLED`; fail explicitly and safely. |
| `scripts/seed_database.py` | New | Idempotently seed the supplied synthetic orders/products without overwriting existing rows. |
| `app.py` | New | Export a top-level FastAPI ASGI app for Vercel discovery. |
| `vercel.json` | New | Configure the single Singapore function region and applicable FastAPI function settings. |
| `tests/test_persistence.py` | New | Offline tests for store contract, idempotent seed behavior, transaction/error paths, durable event mapping, and isolation using controlled fakes. |
| `tests/test_api.py` | Changed | Add injected persistence tests for restart/cross-instance thread continuity, pending approvals, staff sessions, and durable logs. |
| `tests/test_store.py` | Changed | Keep all existing R1-R18 behavior tests and add regression coverage for common in-memory/Postgres store semantics where practical. |
| `tests/test_vercel_entrypoint.py` | New | Check top-level app discovery, safe import behavior, and configuration without real provider/database calls. |
| `pyproject.toml` | Changed | Add the user-approved `psycopg[pool]` and `langgraph-checkpoint-postgres` dependencies. |
| `uv.lock` | Changed | Lock approved database dependencies and compatible transitive dependencies. |
| `.env.example` | Changed | Document database URL names/usage and deployment configuration without values. |
| `README.md` | Changed | Document local database opt-in, migration/seed commands, free-tier constraints, deploy setup, and demo-only privacy warning. |
| `CLIENT-BRIEF.md` | Changed | Record the approved persistence extension and clarify that the original no-persistence exclusion still applies only to default in-memory mode. |
| `TECH-REQUIREMENTS.md` | Changed | Add database/deployment contracts while preserving all existing section 4 to 6 names, inputs, outputs, tools, and log format. |
| `specs/plan.md` | Changed | Add Postgres-backed production state and Vercel deployment boundaries. |
| `specs/roadmap.md` | Changed | Add the mandatory cloud persistence/deployment phase and shift future RAG to the next phase. |
| `specs/tech_stack.md` | Changed | Record approved Postgres, checkpointer, free plans, region, and configuration choices. |
| `specs/README.md` | Changed | Add this feature folder to the reviewed-spec index. |
| `specs/09-neon-vercel-deploy/` | New | Hold the reviewed specification, plan, tasks, and truthful validation evidence. |

No client-side database driver, new authentication provider, ORM, payment
service, or custom-metrics product is added.

## 3. Database and data flow

### Schema and migration

- Store orders, order items, products, refunds, tickets, refund/ticket
  counters, hashed staff sessions, pending approval projections, and sanitized
  JSON events in Postgres.
- Use integer amounts consistent with the existing store data and API; do
  not introduce floating-point money.
- Enforce one refund per order item line with a database unique constraint.
  Recheck all current eligibility rules and perform refund insertion plus
  counter update in one transaction while serializing that order's refund
  checks.
- Use counter rows locked in a transaction for `RF-0001` and `T-0001` IDs so
  rejected operations do not consume identifiers and successful concurrent
  writes cannot duplicate IDs.
- Record migration IDs/checksums. Apply migration DDL separately from
  application startup and never drop production rows in an upgrade.
- Open the explicit migration connection with autocommit enabled so
  `PostgresSaver.setup()` can create its concurrent indexes. Keep each
  application migration inside its existing explicit transaction block.
- Seed source JSON using stable primary keys and insert-if-absent behavior;
  do not run the seed on every request or function cold start.

### Runtime and privacy

- The API keeps injected in-memory defaults for tests and local use without a
  database URL. In deployment/database mode it constructs the persistent
  store/checkpointer/event writer and refuses to serve stateful routes if
  initialization fails.
- Use the pooled URL for runtime queries and the unpooled URL only for
  explicit migration/seed commands. Never include either URL in exceptions,
  responses, logs, or committed files.
- Keep the graph's thread ID as the storage key. Persist the existing
  checkpoint state, including strike count and interrupt state. Store pending
  action projections separately for the existing approval-queue contract.
- Mark a thread active before starting its graph turn. When the stored
  approval actions are absent or only the empty recovery marker exists,
  inspect that thread's checkpoint tasks for the pending interrupt; restore
  its action requests before allowing chat or a staff decision. Clear the
  marker when the checkpoint has no pending interrupt and the thread lock is
  inactive. Preserve active markers during an in-flight turn so a concurrent
  queue read cannot erase them. Do not scan unrelated conversation
  checkpoints to build the staff queue.
- Store only the hash of the opaque staff cookie; use expiry and revocation
  checks in Postgres so requests routed to different instances share
  authorization state.
- Reuse `log_event`'s sanitization/field validation before writing the same
  record to JSONL and Postgres. Database-mode summaries read durable rows;
  local summaries continue reading JSONL.
- Mask the chat input before it becomes durable checkpoint state. The guardrail
  must still evaluate the message and blocked-message events must keep their
  existing reason and response semantics.

## 4. Vercel and free-plan setup

- Use the existing GitHub repository and a new Vercel project, with the
  FastAPI app exported from a top-level entrypoint.
- Target Vercel Hobby and Neon Free only. Official plan terms and quotas can
  change; recheck them at provisioning/deployment time and stop if a free
  configuration is not available. Do not enable a paid plan, paid add-on, or
  spending feature.
- Set Vercel's single function region to `sin1` and Neon to
  `aws-ap-southeast-1`; verify the deployment's actual selected regions.
- Add environment variable names to the example file, not their values.
  Obtain separate, explicit consent before transmitting actual secret values
  to Vercel.
- Do not configure production secrets in a feature preview. Production
  secrets are needed only after the merged primary-branch deployment is
  scheduled and individually approved.
- Exclude LangSmith production tracing by default and keep the deployment
  `LANGSMITH_TRACING=false`; avoid sending user input to additional
  observability services.
- Vercel Hobby terms permit use of submitted content for AI/model training
  and third-party sharing. The deployed page and README must clearly prohibit
  real customer/personal information and describe the public demo limitation.

## 5. Test plan

| Test name | Checks criterion | Test file |
|---|---|---|
| `test_DEP2_seed_is_idempotent_and_preserves_catalog` | DEP-2a | `tests/test_persistence.py` |
| `test_DEP2_postgres_store_preserves_safe_order_projection`, `test_DEP2_postgres_store_preserves_product_projection` | DEP-2b, DEP-5a | `tests/test_persistence.py` |
| Live synthetic checkpoint and approval-restart smoke | DEP-3a, DEP-3b | Manual, after Neon setup |
| `test_DEP3_postgres_state_persists_approvals_and_hashes_sessions`, `test_DEP3_expired_postgres_staff_session_is_rejected` | DEP-3c | `tests/test_persistence.py` |
| `test_DEP8_postgres_event_sink_persists_redacted_summary` | DEP-3d, DEP-7a, DEP-8a | `tests/test_persistence.py` |
| `test_DEP3_checkpointed_interrupt_recovers_missing_approval_projection`, `test_DEP3_empty_recovery_marker_is_cleared_without_interrupt` | DEP-3e | `tests/test_api.py` |
| `test_DEP3_active_empty_marker_is_retained_until_thread_finishes` | DEP-3e | `tests/test_api.py` |
| `test_DEP3_postgres_recovery_marker_is_idempotent`, `test_DEP3_postgres_recovery_marker_survives_active_thread_lease` | DEP-3e | `tests/test_persistence.py` |
| Existing offline API suite | DEP-4a | `tests/test_api.py` |
| `test_DEP4_vercel_mode_requires_database_url`, `test_DEP14_storage_errors_fail_explicitly_without_leaking_details` | DEP-4b, DEP-14a | `tests/test_api.py` |
| `test_DEP6_postgres_refund_is_rechecked_and_uses_stable_id` | DEP-6a (offline rule/sequence coverage) | `tests/test_persistence.py` |
| `test_DEP7_durable_chat_input_is_masked_without_changing_guardrail_reason`, `test_L4_configured_credentials_are_redacted_from_text` | DEP-7a | `tests/test_api.py`, `tests/test_logs.py` |
| `test_DEP9_migration_tracking_is_idempotent` | DEP-9a | `tests/test_persistence.py` |
| `test_DEP9_migration_uses_autocommit_for_checkpoint_setup` | DEP-9b | `tests/test_persistence.py` |
| `test_DEP10_migration_url_requires_explicit_unpooled_setting` | DEP-10a | `tests/test_persistence.py` |
| `test_DEP11_vercel_entrypoint_import_is_lazy`, `test_DEP11_vercel_config_includes_runtime_assets` | DEP-11a | `tests/test_vercel_entrypoint.py` |
| `test_DEP12_demo_documentation_warns_against_real_data` | DEP-12a | `tests/test_vercel_entrypoint.py` |
| Existing suite | DEP-4a, DEP-5a | `uv run pytest` |
| Live Neon smoke | DEP-1a through DEP-10a | Manual, using only synthetic rows and the new project |
| Vercel preview/production smoke | DEP-11a through DEP-15a | Manual after secret-transfer approval and merge gate |

Automated tests remain offline and use fake models plus controlled database
adapters. Live Neon concurrency, checkpoint/restart, and Vercel checks are separate
release evidence; they do not become a dependency of `uv run pytest`.

## 6. Risks

| Risk | Mitigation |
|---|---|
| Original API and frontend specs promise process-local state | Explicitly supersede only the state-lifetime behavior for database-backed deployment; retain the in-memory local/test path. |
| Postgres semantics differ from the current in-memory store | Preserve the public store contract, use focused compatibility tests, and manually verify synthetic boundary cases against the new Neon project. |
| Concurrent approval/refund writes race | Use cross-instance database coordination, transaction boundaries, uniqueness constraints, and conflict responses; test race cases. |
| PII is checkpointed before middleware masks it | Mask input at the API boundary before durable checkpointing, and assert stored values in tests. |
| A process stops after an approval interrupt is checkpointed but before its projection is written | Write a recovery marker before graph execution and reconcile only marked threads from their checkpoint state before exposing or resuming approvals. |
| Neon Free suspends idle compute or reaches a quota | Use the pooled connection, allow normal wake-up behavior, report failures explicitly, monitor usage, and do not upgrade automatically. |
| Vercel build imports the app without runtime secrets | Keep build/import side-effect-free; do not make a database call, migration, seed, or model request during import. |
| Vercel Hobby terms differ from an actual commercial deployment need | Describe the deployment as educational/non-commercial only; pause before any business use or paid-plan decision. |
| Secret values are copied to the wrong environment or exposed | Keep values out of source control and chat; require explicit destination/value consent and verify only variable names after configuration. |
| Vercel and Neon free limits or terms change | Recheck official documentation before provisioning; stop rather than accept paid billing or terms that exceed the approved demo scope. |
