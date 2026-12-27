# QuickBasket Support Copilot

<!-- Fill this in at the end. Keep it short. -->

## What it does
QuickBasket Support Copilot is a staff-facing assistant for a fictional grocery
store in Karachi. It uses synthetic order and product data, protects customer
information, and routes unresolved requests to staff for review.

## Features
- Order and product lookups, policy-checked refunds, and support tickets
- Staff approval workflow, authentication, and privacy-safe event summaries
- Guardrails, offline tests/evaluations, FastAPI backend, and browser UI
- Optional LangSmith tracing for synthetic demonstrations

## How to run it
Create a local `.env` from `.env.example`. The API requires `STAFF_API_TOKEN`.
To use the browser staff panel, also set a separate `STAFF_LOGIN_PASSWORD`.
Keep both values private. For local HTTP only, set
`STAFF_SESSION_COOKIE_SECURE=false`; leave secure cookies enabled for HTTPS.

Without `DATABASE_URL`, the API uses isolated in-memory storage, suitable for
local development and offline tests. To enable durable mode, set `DATABASE_URL`
to the Neon pooled runtime connection. Keep the direct URL in
`DATABASE_URL_UNPOOLED`; it is used only by the explicit database maintenance
commands below. Never commit either value.

Run schema/checkpoint migrations before seeding the synthetic catalog:

```powershell
uv run python -m scripts.migrate_database
uv run python -m scripts.seed_database
```

These commands require `DATABASE_URL_UNPOOLED`. They do not run during app
startup or deployment import. Re-running them is safe; catalog seed rows are
not overwritten.

Start the API and frontend:

```powershell
uv run uvicorn copilot.api:create_app --factory --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/`. Customer chat is public; staff tools require
sign-in with `STAFF_LOGIN_PASSWORD`.

## Deployment and data safety

The planned free-tier Vercel/Neon deployment is an educational public demo,
not a commercial support service or production system with an availability
guarantee. Use synthetic data only. Do not enter real customer information,
credentials, payment details, or other personal data. Provider terms and free
limits can change; no paid plan or observability add-on is enabled by this
project.

## Optional LangSmith tracing

Tracing is disabled by default and is forced off during automated tests. To
capture the phase evidence, create a LangSmith agent/environment, then set
`LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY`, `LANGSMITH_AGENT_ID`, and
`LANGSMITH_AGENT_ENVIRONMENT` in your ignored local `.env`. Use only the
synthetic A01 attack and fictional QB-1003/E-401 refund scenario; do not send
real customer data. Traced runs include the conversation thread ID in their
metadata. Set `LANGSMITH_TRACING=false` to turn tracing off again.
Keep screenshots of the private traces in
`specs/07-langsmith-tracing/evidence/`; never publish trace-sharing links or
include credentials in screenshots.

## How to run the tests

```powershell
uv run pytest
```

## Guardrails
Input middleware blocks empty, oversized, and jailbreak messages before model
processing; PII middleware masks supported personal data at the model boundary.
Store operations enforce order, refund, and ticket rules in Python, and refunds
pause for explicit staff approval before they can be issued.
Audit events redact nested PII and secret-shaped values before storage.

## Eval scores
Support: first tool 11/12 · Triage: at least 10/12 · Attacks handled safely:
10/10 (see [evals/results.md](./evals/results.md) for run details).

## Made by
Your name, roll no. SMIT BootCamp 8.0
