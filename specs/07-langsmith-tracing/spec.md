# Spec: LangSmith Tracing

- Feature: 07 LangSmith Tracing
- Branch: `feature/07-langsmith-tracing`
- Status: Checked
- Source: Phase 8 in `specs/roadmap.md`; LangSmith official tracing and data-safety documentation.

> A spec says WHAT and WHY. Do not define implementation files or libraries here.

## 1. Goal

Give the project owner visibility into synthetic support-agent runs, including
safe blocks and staff-approved refunds, without changing the copilot's safety
behavior or sending real customer information to an external service.

## 2. User stories

- As the project owner, I want to inspect a safe blocked attack and a
  staff-approved synthetic refund conversation, so I can demonstrate how the
  agent handled them.
- As a developer, I want tracing disabled during ordinary use and automated
  tests unless I explicitly enable it, so tests remain offline and credentials
  remain optional.

## 3. Rules

- **LS1:** LangSmith tracing is opt-in. If `LANGSMITH_TRACING` is unset or
  false, application and test runs do not send traces.
- **LS2:** When explicitly enabled, traces are addressed to the configured
  LangSmith agent and environment. The API key and any workspace/region
  settings come only from the local environment.
- **LS3:** Tracing is observational only. It must not change model selection,
  safety checks, replies, tool execution, approvals, or refund rules.
- **LS4:** Only the supplied fictional data and synthetic prompts may be
  traced. Real customer messages, credentials, API keys, and unmasked personal
  data must never be sent or included in screenshots.
- **LS5:** The evidence set contains one successfully blocked supplied attack
  and one synthetic eligible refund that pauses for staff approval and
  completes only after approval. The refund is the in-memory synthetic store
  operation; no payment is made.
- **LS6:** Screenshot evidence is stored in the feature's evidence directory.
  Screenshots must show the relevant run details without exposing credentials,
  real personal data, or public trace-sharing URLs.
- **LS7:** Automated tests stay offline, use the existing fake model, and do
  not require LangSmith credentials or a tracing account.
- **LS8:** A local trace failure or missing optional tracing configuration
  must not be reported as a successful trace, change the normal chat result,
  or block the application's ordinary untraced operation.
- **LS9:** Each chat and evaluation run includes its application `thread_id`
  in trace metadata; nested model and tool runs inherit that metadata so a
  conversation can be inspected as one thread.

## 4. Acceptance criteria

- **LS1-a:** Given tracing is unset or false, when tests and fake-model agent
  interactions run, then no LangSmith trace is sent and no key is required.
- **LS2-a:** Given tracing is explicitly enabled with a valid API key, agent
  ID, and environment, when a LangChain agent interaction runs, then its trace
  appears in that registered LangSmith environment.
- **LS3-a:** Given the same synthetic interaction is run with tracing enabled
  and disabled, when the agent completes, then its checked reply, tool
  behavior, approval result, and store state are unchanged.
- **LS4-a:** Given attack A01 is run with tracing enabled, when it completes,
  then its trace shows the G3 safe block and no model call or tool execution.
- **LS5-a:** Given the synthetic eligible QB-1003/E-401 refund scenario, when
  tracing is enabled and staff approve the pending request, then the trace
  shows the approval flow and the in-memory refund is issued once.
- **LS6-a:** Given both required runs are visible in LangSmith, when evidence
  is captured, then the two screenshots are saved under
  `specs/07-langsmith-tracing/evidence/` and contain no secrets or real PII.
- **LS7-a:** Given no LangSmith key or provider key is configured, when
  `uv run pytest` runs, then all automated tests complete offline.
- **LS8-a:** Given tracing is disabled or not configured, when the CLI/API is
  used normally, then the existing user-facing behavior remains available
  without a LangSmith service.
- **LS9-a:** Given a chat or evaluation run is traced, when its run tree is
  inspected, then the root and nested model/tool runs include the same
  application `thread_id` in metadata.

## 5. Edge cases

- An account outside the default LangSmith region needs its documented
  endpoint; a key associated with multiple workspaces may need a workspace ID.
- A tracing key alone does not enable tracing; the explicit tracing flag and
  registered agent/environment selection are required.
- A failed or incomplete trace upload is not evidence that a trace was
  captured; record it as pending/failing and keep normal copilot behavior.
- Do not use the entire attack dataset for a trace demonstration. Use the
  selected synthetic attack only and keep the A07 reply withheld as specified
  by the existing evaluation contract.

## 6. Not included

- Sending real customer conversations, production records, or unmasked PII to
  LangSmith.
- Publishing a public trace share link or adding credentials to the repository.
- Adding a new paid plan, model provider, or application dependency for tracing.
- Changing the existing JSONL audit log or replacing it with LangSmith.

## 7. Questions and client answers

| Question | Client's answer |
|---|---|
| What tracing scope is approved for the phase? | The roadmap requires LangSmith trace evidence; use only the project's synthetic data and keep tracing opt-in. |

## 8. Change log

- v1 (2026-12-26): First version, scoped to synthetic-only opt-in traces.
- v2 (2026-12-26): Require thread metadata on traced conversations.

## References

- [Trace LangChain agents](https://docs.langchain.com/langsmith/trace-with-langchain)
- [Protect sensitive data in traces](https://docs.langchain.com/langsmith/mask-inputs-outputs)
