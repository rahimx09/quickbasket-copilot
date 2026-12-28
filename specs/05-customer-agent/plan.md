# Implementation plan

Implement customer_agent.py with injected store, search and desk. Check ownership from ToolRuntime before store calls.
Order middleware as input check, PII, response normalization, tool errors, refund and model limits, then leak detection.
Add customer endpoints in api.py with a separate staff factory. Exercise both through TestClient and defer concrete desk wiring to feature 6.

Run the focused pytest module offline first. Use injected dependencies and temporary storage. Run the regression suite before integration. Review the branch diff for credentials and generated data.
