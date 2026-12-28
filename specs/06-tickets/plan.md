# Implementation plan

Extend Store with transactional SQLite writes and refresh saved records before decisions.
Implement TicketDesk, handover detection and staff operations in tickets.py and cli.py.
Connect api.py and customer_agent.py to triage, refund routing, masked logs and confirmation. Test restart, ownership, transitions and duplicate requests.

Run the focused pytest module offline first. Use injected dependencies and temporary storage. Run the regression suite before integration. Review the branch diff for credentials and generated data.
