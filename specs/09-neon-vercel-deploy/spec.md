# Spec: Neon Persistence and Vercel Deployment

- Feature: 09 Neon persistence and Vercel deployment
- Status: Merged to `main`; live verification in progress

> A spec says WHAT and WHY. See `plan.md` for implementation choices.

## 1. Goal

Persist QuickBasket's supplied store data and mutable application state in a
new Neon Postgres project, then deploy the existing FastAPI application to
Vercel without weakening its business rules, privacy controls, or staff
approval flow.

This is a public, educational/demo deployment of the fictional QuickBasket
project, not a commercial customer-support service. Use made-up data only.

## 2. User stories

- As staff, I want orders, products, refunds, and tickets to remain available
  after a process restart so deployed support records are not lost.
- As a customer, I want my conversation to continue on the same thread even
  if a serverless request reaches a different function instance.
- As staff, I want pending approvals and staff sessions to remain usable
  across function instances and restarts.
- As the project owner, I want a public Vercel deployment backed by a new
  Neon database while remaining on the providers' free plans.

## 3. Rules

- **DEP-1:** Create a new Neon project in the existing Free-plan organization;
  do not reuse an existing project, change plans, add a paid feature, or
  enable a paid usage tier. Use the available Singapore region
  (`aws-ap-southeast-1`) for Neon and the nearby single Vercel Function region
  (`sin1`) when both are available.
- **DEP-2:** In the deployed/database-backed application, orders and products
  are read from Postgres, and refunds and tickets are written to and read from
  Postgres. Seed the supplied synthetic catalog once using an idempotent
  operation; deployment startup must not overwrite live rows from JSON files.
- **DEP-3:** Persist LangGraph conversation checkpoints, pending refund
  approvals, staff sessions, and audit events so state is not dependent on a
  particular Vercel function instance. Preserve the existing endpoint and
  response contracts.
- **DEP-4:** Keep the existing in-memory `Store` behavior as the default for
  local/offline use and tests when no database is configured. A configured
  production/database-backed API must fail clearly if database configuration
  or connectivity is missing; it must never silently fall back to in-memory
  state.
- **DEP-5:** Preserve every existing order, product, ticket, refund, logging,
  privacy, middleware, tool, endpoint, and staff-approval contract. The
  existing `Store(data_dir="data", today=None)` contract continues to provide
  an isolated in-memory store. The cloud-backed implementation uses the same
  public store operations, but its state is shared and durable.
- **DEP-6:** Refund eligibility and amount are rechecked in Python at issue
  time and the database write is atomic. Concurrent requests for one order
  item line cannot issue duplicate refunds. Refused attempts do not consume a
  refund number; successful IDs remain in the `RF-0001` sequence. Ticket IDs
  retain the `T-0001` format.
- **DEP-7:** Only masked/redacted message and decision content may be written
  to durable conversation or audit storage. Never persist provider secrets,
  staff credentials, raw session tokens, or unmasked personal data in audit
  events. Store only a one-way hash of an opaque staff-session cookie.
- **DEP-8:** Persist the existing JSONL event shape and summary semantics.
  Local mode continues writing `logs/copilot.jsonl`; database-backed mode
  also retains sanitized events durably so staff summaries survive Vercel
  instance replacement. No new public API endpoint is required.
- **DEP-9:** Schema changes are versioned and run explicitly before deploy.
  Applying a migration twice is safe. The Vercel build/import path does not
  create or mutate database schema, seed data, or run a real model call.
- **DEP-9b:** The explicit migration command applies application migrations
  transactionally and initializes LangGraph's Postgres checkpointer in
  autocommit mode so its concurrent index setup is valid.
- **DEP-10:** `DATABASE_URL` is the pooled runtime connection. The direct
  connection is used only by local migration/seed operations and is not
  required at runtime. Secret values remain out of Git and chat.
- **DEP-11:** Deploy the FastAPI app as a Vercel Python Function with a
  discoverable top-level ASGI app. Keep the existing same-origin frontend,
  protected staff routes, and HTTPS cookie behavior.
- **DEP-12:** “Production deployment” in this phase means a public demo on
  Vercel Hobby and Neon Free, not commercial operation or an SLA-backed
  service. Vercel Hobby is restricted to personal/non-commercial use. Do not
  enter real customer information; the provider's Hobby terms may permit
  model training or third-party sharing of submitted content.
- **DEP-13:** Do not enable Vercel Custom Metrics/Observability Plus or other
  paid observability add-ons. Keep the app's privacy-safe event logging.
- **DEP-14:** No automated deletion/retention policy is introduced. The owner
  must monitor free-tier quotas and request approval before any paid upgrade
  or paid service is enabled. If a free-tier limit is reached, surface a
  clear failure rather than changing plans or discarding records silently.
- **DEP-15:** Production deployment occurs only after the feature branch has
  passed validation and is merged to the repository's primary branch.
  Uploading secrets to Vercel requires separate, explicit approval naming
  each secret and destination.

## 4. Acceptance criteria

- **DEP-1a:** Given the authorized Neon account, when the new database project
  is created, then it belongs to the existing Free-plan organization in
  Singapore and no existing database or subscription is modified.
- **DEP-2a:** Given the initial seed command runs twice, when the catalog is
  queried, then all 25 supplied orders and 20 supplied products are present
  exactly once and existing database records are not overwritten.
- **DEP-2b:** Given the database-backed API is restarted, when staff list
  tickets/refunds or the API reads orders/products, then the same committed
  records and safe projections remain available.
- **DEP-3a:** Given a chat thread has prior messages, when a later request is
  handled by another app instance or after a restart, then it resumes the
  same thread without sharing messages with another thread.
- **DEP-3b:** Given an agent pauses for refund approval, when the server
  restarts before staff decide, then the staff queue still lists safe
  approval details and one valid decision resumes that same checkpoint.
- **DEP-3c:** Given staff log in on one function instance, when a later staff
  request reaches another instance, then the same unexpired cookie remains
  authorized; logout and expiry invalidate it.
- **DEP-3d:** Given an event is emitted in database mode, when the original
  function instance disappears, then the durable event is included in the
  staff log summary and remains PII/secret-safe.
- **DEP-3e:** Given a chat turn is about to run, when the API records a durable
  per-thread recovery marker before invoking the graph and the process stops
  after an approval interrupt is checkpointed but before its projection is
  saved, then the approval queue, approval decision route, and same-thread
  chat route reconstruct the pending actions from that checkpoint after the
  thread lock is released or expires, persist the safe projection, and do not
  resume or execute the action without a staff decision. If the checkpoint has
  no pending interrupt, preserve the marker while its lock is active; clear it
  after the lock ends and show no approval.
- **DEP-4a:** Given tests run without `DATABASE_URL`, when the existing
  in-memory API/store tests execute, then they remain isolated, offline, and
  pass without model credentials or a database.
- **DEP-4b:** Given database mode is selected but its URL is absent or the
  database is unreachable, when the API starts or handles a request, then it
  reports a clear operational error and does not report a successful
  in-memory operation.
- **DEP-5a:** Given existing order/refund/API/guardrail tests, when the
  database extension is added, then exact existing names, inputs, outputs,
  tool names, response shapes, and JSONL event fields remain compatible.
- **DEP-6a:** Given two concurrent attempts to refund the same eligible item
  line, when both transactions finish, then at most one refund exists and a
  rejected/ineligible attempt consumes no refund ID.
- **DEP-7a:** Given customer text contains a supported PII pattern, when it
  is checkpointed or logged, then the stored content contains the applicable
  R5 redaction label and never the raw value.
- **DEP-8a:** Given the same event sequence is written locally and in
  database mode, when summarized, then all eight existing log counters match
  and event JSON retains the exact required fields and levels.
- **DEP-9a:** Given the migration command is run more than once, when the
  schema is inspected, then each migration is applied once and no user data
  is dropped or replaced.
- **DEP-9b:** Given the explicit migration command initializes the LangGraph
  Postgres checkpointer, when `PostgresSaver.setup()` creates its indexes,
  then it runs outside a transaction block while application SQL migrations
  retain their explicit transaction boundaries.
- **DEP-10a:** Given runtime configuration, when database connections are
  opened, then pooled `DATABASE_URL` is used by the app and direct connection
  credentials are used only by the explicit migration/seed operation.
- **DEP-11a:** Given a Vercel build with the approved Python version and
  configured environment, when the FastAPI entrypoint is discovered, then
  the frontend and existing API routes are served by the same app.
- **DEP-12a:** Given the public demo is shared, when it is used, then its
  documentation states that it is non-commercial and accepts synthetic data
  only; no real customer data or payment integration is present.
- **DEP-13a:** Given the selected plans are free, when deployment settings
  are inspected, then no paid metric product, plan upgrade, or billing
  enabling operation was performed.
- **DEP-14a:** Given a provider quota/limit is unavailable, when persistence
  fails, then the API exposes an explicit safe error and preserves the
  existing records; it does not switch plans or silently discard data.
- **DEP-15a:** Given deployment validation succeeds, when the feature branch
  is reviewed, then production is deployed only from the merged primary
  branch; secret transfer is separately approved before configuration.

## 5. Edge cases

- Two simultaneous refund attempts target the same order/SKU.
- A process stops after the LangGraph checkpoint records an interrupt but
  before the API updates its pending-approval projection; the durable
  recovery marker must allow the projection to be rebuilt from the checkpoint.
- A database connection fails while writing a ticket, refund, session, or
  event; the caller must not receive a success-shaped response.
- A staff session expires or is revoked while another request is in flight.
- A migration is interrupted or re-run.
- The database is temporarily suspended by Neon scale-to-zero and needs to
  wake before answering a request.
- A branch/preview deployment has no database credentials; it must not
  connect to or mutate production records.
- A provider changes its free-tier limits, terms, or available regions.

## 6. Not included

- Commercial deployment, paid-plan upgrades, production SLA, or guaranteed
  uptime.
- Real customer data, real payments, SMS, WhatsApp, customer accounts, or
  external customer-system integrations.
- RAG, embeddings, vector storage, or a new document corpus.
- Automatic destructive cleanup, automated backups beyond the provider's
  Free-plan features, or database failover across regions.
- Custom metrics that require Vercel Pro/Enterprise or Observability Plus.

## 7. Client decisions

| Question | Client's answer |
|---|---|
| Which four datasets should move to a live database? | Orders, products, refunds, and tickets. |
| Which database/deployment targets and plan limits apply? | Create a new Neon project; deploy to Vercel; keep both on free tiers. |
| May the project add a PostgreSQL driver? | Approved: `psycopg`. |
| May deployment-specific runtime state also be persisted? | Approved: persist chat/checkpoint state, pending approvals, staff sessions, and audit events for serverless correctness. |
| May LangGraph's PostgreSQL checkpointer be added? | Approved: add `langgraph-checkpoint-postgres`. |
| May the project be deployed to production? | Authorized, after the reviewed feature is merged and with explicit approval before transferring secret values to Vercel. |
| Which region should be used? | Use Singapore (`aws-ap-southeast-1` for Neon and `sin1` for Vercel) as the documented latency-oriented choice for Karachi, subject to provider availability. |
| What does “production” mean under the free-tier constraint? | Public educational/demo deployment only, not a commercial customer-support service. |

## 8. Change log

- v1: Initial approved Neon persistence and Vercel demo-deployment scope.
- v2: Require autocommit for LangGraph Postgres checkpointer initialization.

## 9. Official references

- [Neon pricing and Free plan](https://neon.com/pricing)
- [Neon pooled versus direct connections](https://neon.com/docs/connect/choose-connection)
- [LangGraph short-term memory with PostgresSaver](https://docs.langchain.com/oss/python/langgraph/add-memory)
- [Vercel FastAPI deployment](https://vercel.com/docs/frameworks/backend/fastapi)
- [Vercel function regions](https://vercel.com/docs/functions/configuring-functions/region)
- [Vercel pricing](https://vercel.com/pricing)
- [Vercel Terms of Service, Hobby Plan](https://vercel.com/legal/terms#hobby-plan)
