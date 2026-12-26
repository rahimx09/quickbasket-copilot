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
