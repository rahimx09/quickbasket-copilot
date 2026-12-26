# Validation: LangSmith Tracing

- Feature: 07 LangSmith Tracing
- Branch: `feature/07-langsmith-tracing`
- Status: Planned

## Acceptance evidence

| Requirement | Evidence | Result |
|---|---|---|
| Tracing is disabled unless explicitly enabled | `.env.example`, pytest isolation, and local smoke check | Pending |
| LangSmith agent/environment settings are documented | `.env.example` and README review | Pending |
| Tracing does not change agent safety or refund behavior | Offline regression suite and synthetic refund trace | Pending |
| A01 safe-block trace is captured | Private LangSmith run and reviewed screenshot | Pending |
| Approved QB-1003/E-401 trace is captured | Private LangSmith run and reviewed screenshot; one in-memory refund | Pending |
| Offline tests need no LangSmith/provider credentials | Full pytest suite with tracing disabled | Pending |
| Screenshots contain no secrets or real PII | Manual screenshot review | Pending |

## Commands

```powershell
uv run pytest
uv lock --check
git diff --check
```

Live LangSmith verification requires an account, a registered agent/environment,
and credentials configured only in the ignored local `.env`. Never paste keys
into chat, source, test output, screenshots, or commits. The trace examples use
fictional data only.

## Evidence

- Offline tests: pending implementation.
- Live safe-block trace: pending local LangSmith setup.
- Live synthetic refund trace: pending local LangSmith setup.
- Screenshot review: pending trace capture.
