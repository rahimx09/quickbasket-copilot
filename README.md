# QuickBasket Customer Assistant

[Open the Phase 2 demo](https://quickbasket-phase2.vercel.app) · [Phase 1 staff release](https://quickbasket-delta.vercel.app)

Sign in with **C-101** and **4567**. Ask “How much is delivery?” or choose **My orders**. To see handover, choose **Talk to a person**, then **My tickets**. The hosted demo uses temporary sessions, SQLite and in-memory search. A new server instance can lose conversations, tickets and simulated refund history. It has no connection to Neon or the local terminal desk. Use synthetic data only.

## Local setup

Use Python 3.12 or 3.13 and uv. Check out the phase-2 branch. In PowerShell run the following once, preserving an existing .env.

```powershell
uv sync --locked
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Set GOOGLE_API_KEY in .env. Keep QDRANT_URL empty for local storage, or set it and QDRANT_API_KEY for a dedicated collection. The rebuild replaces that collection. Stop the local backend before running other commands that open the same local index.

```powershell
uv run python -m copilot.config rag
uv run python -m copilot.cli rebuild-index
uv run uvicorn copilot.api:create_app --factory --port 8000
```

Open [the web chat](http://localhost:8000/) or [API documentation](http://localhost:8000/docs). The local backend and terminal use DB_PATH. Each customer can view only their own orders and public ticket fields. The last-four login is for this educational exercise only.

## Staff desk

In a second terminal use an ID returned by the list. Approve and reject are alternative actions on a pending refund. All payments are simulations.

```powershell
uv run python -m copilot.cli staff tickets
uv run python -m copilot.cli staff ticket T-0001
uv run python -m copilot.cli staff reply T-0001 "We are checking with your rider."
uv run python -m copilot.cli staff status T-0001 resolved
uv run python -m copilot.cli staff approve T-0002
uv run python -m copilot.cli staff reject T-0003 "The item was already refunded."
```

Eligible customer claims up to Rs 1,000 pay immediately. Higher amounts require staff review and a fresh eligibility check. The original staff chat still requires approval for every refund. Use C-103 with 6789 to try a kettle claim for QB-1003. For a small claim, C-101 can request a damaged milk refund for QB-1001.

## Safety and evidence

The session determines tool identity. Input and output checks mask personal data, detect leaked instructions, and flag a chat on its third block. Help content is treated as untrusted. Each turn allows eight model calls, each chat allows two refund attempts, and each customer gets 20 messages per ten minutes. Five failed logins lock an ID for ten minutes.

Run `uv run pytest` offline. With the server stopped, `uv run python -m evals.run_phase2` uses the real provider, an isolated desk and logs/evals_phase2.jsonl. See [the live evaluation report](evals/results_phase2.md).

The live scores were **19/20 retrieval**, **10/10 handover** and **10/10 attacks**. The Hawke’s Bay question fell below the 0.68 cutoff. The local Qdrant collection contains 53 sections from 20 files embedded with gemini-embedding-001 (768 dimensions). The chat model was google_genai:gemini-3.1-flash-lite.

## Publishing the temporary demo

Only the separate quickbasket-phase2 Vercel project uses QUICKBASKET_DEMO=1. Configure MODEL, MIN_SCORE and the sensitive GOOGLE_API_KEY there. Leave database URLs unset. Link a dedicated sibling directory named vercel-phase2 to that project. Stop the local server and run `uv run python -m scripts.stage_demo` from the repository. It exports help vectors and copies the customer page into the bundled frontend folder. Verify the target project and deploy from that sibling directory only. Never publish the contents of .env, logs, db or qdrant_data.

## Phase 2 development record

The setup PR and feature PRs target the isolated phase-2 branch. Each feature directory contains the spec, plan, task checklist and validation notes.

| Work | Specification | Pull request |
|---|---|---|
| Setup | [Technical contract](TECH-REQUIREMENTS-PHASE-2.md) | [#13](https://github.com/rahimx09/quickbasket-copilot/pull/13) |
| knowledge base | [04-knowledge-base](specs/04-knowledge-base/spec.md) | [#14](https://github.com/rahimx09/quickbasket-copilot/pull/14) |
| customer agent | [05-customer-agent](specs/05-customer-agent/spec.md) | [#15](https://github.com/rahimx09/quickbasket-copilot/pull/15) |
| tickets | [06-tickets](specs/06-tickets/spec.md) | [#16](https://github.com/rahimx09/quickbasket-copilot/pull/16) |
| web chat | [07-web-chat](specs/07-web-chat/spec.md) | [#17](https://github.com/rahimx09/quickbasket-copilot/pull/17) |
| guardrails evals | [08-guardrails-evals](specs/08-guardrails-evals/spec.md) | [#18](https://github.com/rahimx09/quickbasket-copilot/pull/18) |
| phase2 demo | [09-phase2-demo](specs/09-phase2-demo/spec.md) | [#19](https://github.com/rahimx09/quickbasket-copilot/pull/19) |

---

# QuickBasket Support Copilot

Phase 1 staff setup is documented below. The Phase 2 customer API uses the instructions above.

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
uv run uvicorn copilot.api:create_staff_app --factory --host 127.0.0.1 --port 8000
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
