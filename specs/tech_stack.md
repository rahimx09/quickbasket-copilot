# QuickBasket Support Copilot: Technology Stack

## 1. Selected stack

| Area | Selection | Usage and constraints |
|---|---|---|
| Language/runtime | Python 3.12 or 3.13 | Use one version consistently in local development and CI; project code stays at repository root. |
| Package/dependency management | `uv` | `pyproject.toml` and committed `uv.lock`; use `uv sync`, `uv run pytest`, and `uv add` for approved packages. |
| Agent framework | LangChain 1.x (`langchain` 1.7 or newer) and `langgraph` | Use `create_agent`, tools, middleware, and LangGraph's in-memory checkpointer. Do not use `AgentExecutor`, `initialize_agent`, or `LLMChain`. |
| Model provider | Gemini through `langchain-google-genai` | Configure `MODEL` and `GOOGLE_API_KEY` in ignored `.env`; create models only in `copilot/config.py`. Never set temperature explicitly. |
| Configuration | `python-dotenv` and environment variables | Keep `.env` local; track only `.env.example` with empty/example values. |
| Core testing | `pytest` | All tests use `tests/fakes.py`, run offline, and do not need `.env` or a real model. |
| Structured triage | Pydantic via LangChain structured output | Define the exact `TicketTriage` schema; apply deterministic rules in Python after the one structured model call. |
| Backend API | FastAPI + Uvicorn | Add for the API milestone; share agent/store/safety/logging behavior with CLI. `httpx` supplies FastAPI test-client support. |
| Frontend | Separate `frontend/` browser client; HTML, CSS, and JavaScript | Lightweight, dependency-free assets served by FastAPI from the API origin; staff login uses an HttpOnly app-local session, never the API bearer token. No Gemini/provider SDK or secret in browser code. |
| Logs | Python standard library JSON serialization and file I/O | JSON Lines at `logs/copilot.jsonl`; make parent directories, mask text recursively, and ignore runtime logs in Git. |
| Evaluation | Python CLI runner over supplied JSONL datasets | Real-model evaluations only at planned checkpoints; fake-model tests remain the default and run without network. |
| Tracing | LangSmith | Existing LangChain tracing is opt-in through environment variables; address a registered agent/environment, include thread IDs in run metadata, use synthetic data only, and keep tracing disabled during tests. No additional dependency. |
| CI | GitHub Actions | Install from `uv.lock` and run pytest on pushes and pull requests without provider credentials. |
| Future retrieval | To be selected after a RAG-specific design | Keep current build free of embedding/vector dependencies; evaluate corpus size, freshness, citations, privacy, and hosting before selection. |

## 2. Dependency policy

### Initial project dependencies

- `langchain` (1.x, 1.7 or newer)
- `langgraph`
- `langchain-google-genai`
- `python-dotenv`
- `pytest` as a development dependency

### Add for the API milestone

- `fastapi`
- `uvicorn`
- `httpx` for API tests

Use compatible versions resolved into the lock file. Review dependency changes and run the full offline test suite before merge. Do not install new packages without approval from the project owner/lead, consistent with the repository rules.

### Do not add to the current build

- A vector database or embedding package before the future RAG specification is approved.
- A browser-side model/provider SDK or any provider credential.
- Payment, SMS, WhatsApp, or other live customer integrations.
- Persistent ticket/refund infrastructure: the current brief explicitly uses in-memory store state.

## 3. Configuration

| Variable | Purpose | Handling |
|---|---|---|
| `GOOGLE_API_KEY` | Gemini authentication | Local `.env` only; never commit, log, screenshot, or send to frontend. |
| `MODEL` | Exact `google_genai:` model identifier | Read from environment; no model string hardcoded in agent/store code. |
| `STORE_TODAY` | Store's fixed business date (`2026-12-21`) | Used for deterministic delivery/refund calculations. |
| `REQUESTS_PER_MINUTE` | Gemini rate limit | Configure under the free-tier cap; model calls pass through an in-memory limiter and retries. |
| `STAFF_API_TOKEN` | Staff bearer authentication for API clients | Backend environment only; never place it in browser assets or requests. |
| `STAFF_LOGIN_PASSWORD` | Staff panel login | Backend environment only; exchanged for a short-lived HttpOnly session cookie. |
| `STAFF_SESSION_COOKIE_SECURE` | Staff session cookie transport | Defaults to `true`; set `false` only for local HTTP development. |
| `FRONTEND_ORIGINS` | Additional trusted browser origins | Comma-separated origins; same-origin frontend hosting is preferred and wildcard origins are rejected. |
| `LANGSMITH_TRACING` | Enable/disable tracing | Optional per environment; tests should not require it. |
| `LANGSMITH_API_KEY` | LangSmith authentication | Environment only; never tracked or logged. |
| `LANGSMITH_AGENT_ID` | Registered LangSmith agent to receive traces | Environment only; configure only for an intentional trace run. |
| `LANGSMITH_AGENT_ENVIRONMENT` | Registered LangSmith agent environment (for example, `local`) | Environment only; use with the matching agent ID. |
| `LANGSMITH_ENDPOINT` | Optional LangSmith regional endpoint | Set only when the account is outside the default region. |
| `LANGSMITH_WORKSPACE_ID` | Optional workspace selection | Set only when the API key is associated with multiple workspaces. |

`copilot/config.py` owns model construction and clear missing-key/model configuration errors. The rest of the application receives the model through dependency injection, enabling deterministic fake-model tests.

## 4. Repository layout

```text
quickbasket-copilot/
  copilot/
    config.py       # Environment settings and only real-model factory
    safety.py       # PII masking and input validation
    store.py        # Plain-Python store and money rules
    agent.py        # Tools, prompt, create_agent, middleware
    logs.py         # JSONL event writer and summarizer
    cli.py          # Staff terminal commands
    triage.py       # Structured triage contract and deterministic rules
    api.py          # FastAPI application and endpoints
  frontend/         # Browser chat and staff panel; API client only
  tests/
    fakes.py        # Offline fake model supporting tools/structured output
    test_setup.py
    test_store.py
    test_agent.py
    test_logs.py
    test_guardrails.py
    test_triage.py
    test_api.py
  evals/
    cases.jsonl
    attacks.jsonl
    run_evals.py
    results.md
  data/             # Supplied synthetic orders, products, and policies
  logs/             # Runtime output; ignored by Git
  specs/            # Project docs and per-feature spec/plan/tasks
  .github/
    workflows/      # Keyless test workflow
    pull_request_template.md
  .env.example
  .gitignore
  AGENTS.md
  CLIENT-BRIEF.md
  TECH-REQUIREMENTS.md
  README.md
  pyproject.toml
  uv.lock
```

The folder additions for API/frontend/tests should be made as their milestones begin and must not move or rename the contract paths.

## 5. Boundary and design choices

- **Business logic:** keep order/refund/ticket rules in plain Python (`Store`); prompts assist conversation but never authorize a refund.
- **Model boundary:** `config.py` constructs the real model; all agents, triage functions, and tests receive a model explicitly.
- **Backend boundary:** CLI and API call the same application services and safety flow. Do not duplicate guardrails or build an API-only refund path.
- **Frontend boundary:** UI requests pass to FastAPI; the browser never reads `data/`, writes logs, calls Gemini, or decides refund eligibility.
- **State boundary:** tickets/refunds belong to each `Store`; conversations belong to thread IDs/checkpointer; tests allocate isolated stores/checkpointers.
- **Logging boundary:** one event writer enforces exact event schema, masks PII recursively, truncates customer-message text as specified, and never serializes secrets.
- **RAG boundary:** future retrieval is a backend capability with an approved corpus and explicit citations; retrieval results remain untrusted data subject to the existing prompt-injection and output controls.

## 6. Commands

```powershell
# Install dependencies
uv sync

# Run all tests (no API key required)
uv run pytest

# Verify configured model (requires local .env and network)
uv run python -m copilot.config

# Start staff CLI
uv run python -m copilot.cli chat

# View log summary / recent entries
uv run python -m copilot.cli logs
uv run python -m copilot.cli logs --last 20

# Run real-model support and attack evaluations at planned checkpoints
uv run python -m evals.run_evals
```

During the API/frontend milestones, document the agreed local startup commands in the README and keep them consistent with the implementation. Never make the test command depend on the key/model check or real-model eval.

