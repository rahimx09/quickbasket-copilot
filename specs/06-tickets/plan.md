# Implementation plan

Extend Store with transactional SQLite writes and refresh saved records before decisions.
Implement TicketDesk, handover detection and staff operations in tickets.py and cli.py.
Connect api.py and customer_agent.py to triage, refund routing, masked logs and confirmation. Test restart, ownership, transitions and duplicate requests.

Run the focused pytest module offline first. Use injected dependencies and temporary storage. Run the regression suite before integration. Review the branch diff for credentials and generated data.

## Verification

| Given | Action | Expected |
|---|---|---|
| C-101, QB-1001, F-102 | Request a damaged line refund twice | Rs 520 once, then refusal |
| C-103, QB-1003, E-401 | Request a not-working refund | High-priority review, Rs 6500 only after staff approval |
| Active ticket | Staff reply | waiting_on_customer and only public fields returned |
| Resolved case | Reopen or close | Only in_progress or closed allowed |
| Service interruption | Reopen SQLite file | Same IDs and duplicate-payment protection |
