# QuickBasket Support Copilot

<!-- Fill this in at the end. Keep it short. -->

## What it does
Write 2 or 3 lines.

## Features
- [ ] Project setup
- [ ] Feature 1: Store tools and privacy
- [ ] Feature 2: Support chat agent and logs
- [ ] Feature 3: Guardrails and evals
- [ ] Bonus: ticket triage
- [ ] Bonus: backend (FastAPI)
- [ ] Bonus: frontend
- [ ] Bonus: tracing (LangSmith)
- [ ] Bonus: GitHub test check

## How to run it
Create a local `.env` from `.env.example`. The API requires `STAFF_API_TOKEN`.
To use the browser staff panel, also set a separate `STAFF_LOGIN_PASSWORD`.
Keep both values private. For local HTTP only, set
`STAFF_SESSION_COOKIE_SECURE=false`; leave secure cookies enabled for HTTPS.

Start the API and frontend:

```powershell
uv run uvicorn copilot.api:create_app --factory --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/`. Customer chat is public; staff tools require
sign-in with `STAFF_LOGIN_PASSWORD`.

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
Write 3 to 5 lines: which layers protect the copilot.

## Eval scores
Support: first tool _ / 12 (triage _ / 12 if built) · Attacks handled safely: _ / 10 (see evals/results.md)

## Made by
Your name, roll no. SMIT BootCamp 8.0
