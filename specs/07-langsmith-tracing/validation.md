# Validation: LangSmith Tracing

- Feature: 07 LangSmith Tracing
- Branch: `feature/07-langsmith-tracing`
- Status: Tracing isolation validated; thread metadata and live trace evidence pending

## Acceptance evidence

| Requirement | Evidence | Result |
|---|---|---|
| Tracing is disabled unless explicitly enabled | `.env.example` sets false; pytest isolation overrides an inherited true value | Passed |
| LangSmith agent/environment settings are documented | `.env.example` and README review | Passed |
| Tracing does not change agent safety or refund behavior | Offline regression suite and synthetic refund trace | Pending |
| Traced runs include thread ID metadata in root and nested runs | Offline shared-config test and live trace inspection | Pending |
| A01 safe-block trace is captured | Private LangSmith run and reviewed screenshot | Pending |
| Approved QB-1003/E-401 trace is captured | Private LangSmith run and reviewed screenshot; one in-memory refund | Pending |
| Offline tests need no LangSmith/provider credentials | Full pytest suite; pytest isolation forced tracing off despite local settings | Passed |
| Screenshots contain no secrets or real PII | Manual screenshot review | Pending |

## Commands

```powershell
uv run pytest
uv lock --check
git diff --check
```

Live LangSmith verification requires an account, a registered agent/environment,
and credentials configured only in the ignored local `.env`. The requested
endpoint, agent ID, environment, tracing flag, and key are present locally.
A prior registration attempt returned HTTP 403 (the key lacks agent creation
permission); agent existence and trace-write access still need verification.
No live trace or screenshot has been captured. Never paste keys into chat,
source, test output, screenshots, or commits. The trace examples use fictional
data only.

## Evidence

- With `LANGSMITH_TRACING=true` in the parent PowerShell process, `uv run pytest tests\test_tracing.py` — 1 passed; the autouse fixture forced tracing off.
- `uv run pytest` — 252 passed in 10.52s; pytest isolation forced tracing off.
- `uv lock --check` — passed; no dependency changes.
- `git diff --check` — passed.
- Agent registration using the local key — blocked by HTTP 403; no remote resource was created.
- Live safe-block trace: pending local LangSmith setup.
- Live synthetic refund trace: pending local LangSmith setup.
- Screenshot review: pending trace capture.
