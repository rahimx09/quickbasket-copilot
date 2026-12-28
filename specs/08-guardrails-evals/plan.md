# Implementation plan

Before chat, lock counters by customer in api.py. Reuse input, PII, response, tool error, refund limit, model limit and leak middleware in that order.
Filter untrusted help output and redact keys. Exercise guardrails offline with TestClient.
Run evals/run_phase2.py with live embeddings and chat, a disposable store and an isolated log. Report provider failures separately.

Run the focused pytest module offline first. Use injected dependencies and temporary storage. Run the regression suite before integration. Review the branch diff for credentials and generated data.
