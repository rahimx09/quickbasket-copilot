# Implementation plan

Serve web/ through the customer FastAPI factory. Test asset delivery and credential boundaries.
Use same-origin fetch, in-memory credentials and textContent for all untrusted text.
Check mobile layout, sign in, chat, handover, ticket replies, reset and logout.

Run the focused pytest module offline first. Use injected dependencies and temporary storage. Run the regression suite before integration. Review the branch diff for credentials and generated data.

## Verification

| Browser check | Evidence |
|---|---|
| W1 and W2 | Sign in with synthetic credentials and send a help question |
| W3 and W4 | Verify the source element, then ticket number and status |
| W5 and W6 | Request a person, add a staff reply and open My tickets |
| W7 and W8 | Start a new chat and sign out at 360 px without horizontal scrolling |
