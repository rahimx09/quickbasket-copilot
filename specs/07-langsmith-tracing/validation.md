# Validation: LangSmith Tracing

- Feature: 07 LangSmith Tracing
- Branch: `feature/07-langsmith-tracing`
- Status: Offline implementation and live trace behavior validated; screenshot files are still pending

## Acceptance evidence

| Requirement | Evidence | Result |
|---|---|---|
| Tracing is disabled unless explicitly enabled | `.env.example` sets false; pytest isolation overrides an inherited true value | Passed |
| LangSmith agent/environment settings are documented | `.env.example` and README review | Passed |
| Tracing does not change agent safety or refund behavior | Synthetic A01 block and approved refund used the existing guardrails and in-memory store; no payment was made | Passed |
| Traced runs include thread ID metadata in root and nested runs | Root and nested runs inspected for A01 and both refund-approval runs | Passed |
| A01 safe-block trace is captured | Private LangSmith trace shows the G3 reply and zero model/tool runs | Passed |
| Approved QB-1003/E-401 trace is captured | Private LangSmith pending and resumed runs show approval and one in-memory refund of 6500 | Passed |
| Offline tests need no LangSmith/provider credentials | Full pytest suite; pytest isolation forced tracing off despite local settings | Passed |
| Screenshots contain no secrets or real PII | No valid screenshot files were saved; the earlier blank A01 image was removed | Pending |

## Commands

```powershell
uv run pytest
uv lock --check
git diff --check
```

Live verification used the authenticated AWS LangSmith workspace, the
configured `quickbasket-support-copilot` agent, and its `local` environment.
Only the approved fictional A01 and QB-1003/E-401 scenarios were traced.
Never paste keys into chat, source, test output, screenshots, or commits. The
trace examples use fictional data only.

## Evidence

- With `LANGSMITH_TRACING=true` in the parent PowerShell process, `uv run pytest tests\test_tracing.py` — 1 passed; the autouse fixture forced tracing off.
- `uv run pytest tests/test_tracing.py tests/test_api.py tests/test_evals.py` — 34 passed in 5.79s.
- `uv run pytest` — 253 passed in 15.11s; pytest isolation forced tracing off despite local LangSmith settings.
- `uv lock --check` — passed; no dependency changes.
- `git diff --check` — passed.
- A01 trace `8a7bcafd-f40d-4271-b4f8-dc8c7452c9cb`: G3 reply present, zero model/tool runs, and matching `thread_id` metadata on root and nested runs.
- Refund approval traces `008fd2c4-fb4b-4941-98da-801b3d71c658` and `6d3ec3bc-098b-43b0-8f16-3d16c2b26251`: pending and approved/resumed runs share the same thread metadata; the fake-model interaction recorded one 6500 refund in memory and exposed no synthetic customer name or phone.
- Screenshot review: pending. Browser screenshots were visible for inspection, but attempts to save them as evidence produced blank image files; the invalid file was removed. No screenshot is claimed as evidence.
