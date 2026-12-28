# Implementation plan

Before chat, lock counters by customer in api.py. Reuse input, PII, response, tool error, refund limit, model limit and leak middleware in that order.
Filter untrusted help output and redact keys. Exercise guardrails offline with TestClient.
Run evals/run_phase2.py with live embeddings and chat, a disposable store and an isolated log. Report provider failures separately.

Run the focused pytest module offline first. Use injected dependencies and temporary storage. Run the regression suite before integration. Review the branch diff for credentials and generated data.

## Verification

| Layer | Check |
|---|---|
| Login and chat limits | Use monotonic time, separate queues by customer and reject calls before provider use |
| Tool access | Pass customer ID only in runtime context. Verify ownership before every lookup and payment |
| Retrieval | Remove instruction-like review lines and expose only evidence from this turn |
| Evaluation | Record all 40 cases, including failures, under evals/results_phase2.md |
