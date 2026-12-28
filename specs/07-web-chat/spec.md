# 07-web-chat

Status Checked

## Goal and user story
As a mobile shopper I want to ask for help, see citations and return to staff replies.

## Rules and acceptance criteria
- W1 Invalid digits keep the sign-in view and explain the error.
- W2 While a message is pending display typing and disable Send.
- W3 Render each response’s sources beneath it.
- W4 Display the new ticket ID and status together.
- W5 My tickets lists staff replies without internal notes.
- W6 Talk to a person sends an explicit handover request.
- W7 New chat rotates the chat ID and logout drops credentials.
- W8 At 360 pixels wide controls fit. No provider secrets or external requests.

## Edge cases
W6 Talk to a person sends an explicit handover request.

W7 New chat rotates the chat ID and logout drops credentials.

W8 At 360 pixels wide controls fit. No provider secrets or external requests.

## Scope and decisions
Use synthetic records only. The Phase 2 client brief overrides conflicting staff behavior only on the customer surface. Real payments and external messaging are excluded.

## History
2026-12-28 Initial specification.
