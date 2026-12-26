# Plan: LangSmith Tracing

- Spec: `specs/07-langsmith-tracing/spec.md`
- Branch: `feature/07-langsmith-tracing`

> This plan implements the checked tracing behavior without changing agent contracts.

## 1. Approach

Use LangChain's existing automatic LangSmith tracing, enabled only by
environment configuration. Do not add a second tracing wrapper around the
agent: it already emits the nested model/tool/approval run tree through the
LangChain integration. Keep `LANGSMITH_TRACING=false` in the example
configuration and force it off for every pytest run, even if a developer's
local `.env` enables it.

Pass the same application thread ID as both LangGraph checkpoint configuration
and LangSmith metadata for every CLI, API, and evaluation invocation. Verify
that LangSmith propagates the metadata through nested model and tool runs.

The current official LangSmith setup requires a registered agent ID and
environment along with the API key and tracing flag. Document the optional
regional endpoint and workspace ID without giving them example secret values.
Never read or print the local key in commands or reports.

For manual evidence, configure the local LangSmith account, run the supplied
A01 block and one synthetic eligible refund using the existing agent/approval
flow, then save private-dashboard screenshots under
`specs/07-langsmith-tracing/evidence/`. Use no real customer data. Automated
tests continue to use fake models and do not need this account.

## 2. Files

| File | New or changed | What it does |
|---|---|---|
| `.env.example` | Changed | Set tracing off by default and document optional LangSmith agent, environment, key, region, and workspace settings. |
| `README.md` | Changed | Explain account setup, opt-in tracing, synthetic-only use, and how to disable tracing. |
| `copilot/agent.py` | Changed | Provide a shared config containing both the checkpoint thread ID and trace metadata. |
| `copilot/api.py`, `copilot/cli.py`, `evals/run_evals.py` | Changed | Use the shared thread config for every production and evaluation run. |
| `tests/conftest.py` | New | Override `LANGSMITH_TRACING=false` for every pytest test so a local `.env` cannot trigger external trace uploads. |
| `tests/test_tracing.py` | Changed | Assert that the shared thread config carries the ID in checkpoint configuration and trace metadata. |
| `specs/tech_stack.md` | Changed | Document the current tracing configuration and no-new-dependency decision. |
| `specs/roadmap.md` | Changed | Clarify agent/environment selection, opt-in behavior, and the evidence location for Phase 8. |
| `specs/README.md` | Changed | List the new feature specification folder. |
| `specs/07-langsmith-tracing/` | New | Record scope, plan, task sequence, and truthful validation evidence. |
| `specs/07-langsmith-tracing/evidence/` | New when captured | Store only the two reviewed dashboard screenshots; never store trace exports, logs, or credentials. |

No application code or dependency change is planned: tracing is an existing
LangChain integration controlled by environment variables.

## 3. Configuration

Required only for a deliberate live trace run:

```dotenv
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=<local-only secret>
LANGSMITH_AGENT_ID=<registered agent identifier>
LANGSMITH_AGENT_ENVIRONMENT=local
```

Optional `LANGSMITH_ENDPOINT` is used for non-default regions, and
`LANGSMITH_WORKSPACE_ID` is only needed when the key is associated with
multiple workspaces. Keep all values in the ignored local `.env`; do not
include them in commits or screenshots.

## 4. Test plan

| Check | Acceptance criteria | Method |
|---|---|---|
| Pytest tracing isolation | LS1-a, LS7-a | Autouse pytest fixture sets tracing false before project `.env` loading; run the full suite with no LangSmith credential. |
| Thread trace metadata | LS9-a | Offline-test the shared invocation config; inspect the authorized live traces to confirm root and nested model/tool runs carry the same thread ID. |
| Configuration documentation | LS1-a, LS2-a | Review `.env.example` and README for opt-in defaults, current agent/environment variables, and secret handling. |
| Safe-block trace | LS4-a | With an authorized local LangSmith setup, trace only supplied attack A01; verify exact G3 output and absence of model/tool runs. |
| Approved-refund trace | LS3-a, LS5-a | With synthetic store data and an injected/approved test interaction, inspect the pending interrupt and approved result; verify one in-memory refund and no payment. |
| Disable behavior | LS1-a, LS8-a | Turn tracing off and verify the standard fake-model tests and normal app startup remain functional. |
| Evidence review | LS6-a | Inspect the two screenshots for selected runs, secret leakage, real PII, and public share links before tracking them. |
| Repository checks | All | `uv run pytest`, `uv lock --check`, and `git diff --check`; confirm there are no dependency, log, `.env`, or data-file changes. |

## 5. Risks

- **A local `.env` can accidentally trace tests:** force tracing off in the
  pytest process before application code loads dotenv.
- **Trace capture can include model inputs and tool results:** use only the
  synthetic fixtures and supplied fictional order records for evidence.
- **LangSmith setup may require an account-specific agent/environment or
  regional endpoint:** document prerequisites and mark live evidence pending
  if credentials/account setup are unavailable; do not fabricate results.
- **Tracing failures can confuse the validation result:** keep disabled
  application behavior intact and report actual upload failures clearly.
- **Screenshots may expose sensitive dashboard content:** capture only the
  selected private traces, review before commit, and never create public links.
