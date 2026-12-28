# Implementation plan

Implement customer_agent.py with injected store, search and desk. Check ownership from ToolRuntime before store calls.
Order middleware as input check, PII, response normalization, tool errors, refund and model limits, then leak detection.
Add customer endpoints in api.py with a separate staff factory. Exercise both through TestClient and defer concrete desk wiring to feature 6.

Run the focused pytest module offline first. Use injected dependencies and temporary storage. Run the regression suite before integration. Review the branch diff for credentials and generated data.

## Verification

| Surface | Input | Output and evidence |
|---|---|---|
| POST /api/login | C-101 and 4567 | Opaque token and name, validated by test_A2_logout |
| POST /api/chat | Same chat ID with two customers | Distinct histories in test_A6_same_chat_id_different_users |
| GET /api/tickets | Bearer token | Public fields only in test_G14_tickets |
| POST /api/logout | Active token | Same token gets 401 on the next protected request |
| GET /api/health | No token | Service status without customer data |
