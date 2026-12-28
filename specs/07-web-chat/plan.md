# Implementation plan

Serve web/ through the customer FastAPI factory. Test asset delivery and credential boundaries.
Use same-origin fetch, in-memory credentials and textContent for all untrusted text.
Check mobile layout, sign in, chat, handover, ticket replies, reset and logout.

Run the focused pytest module offline first. Use injected dependencies and temporary storage. Run the regression suite before integration. Review the branch diff for credentials and generated data.
