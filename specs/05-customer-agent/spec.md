# 05-customer-agent

Status Done

## Goal and user story
As a shopper I want a private conversation about my orders with verifiable help answers.

## Rules and acceptance criteria
- A1 Wrong ID and wrong digits both return the same 401 detail.
- A2 Correct digits issue an opaque token invalidated on logout.
- A3 A message claiming C-103 cannot override C-101.
- A4 Bind only the eight tools listed in A4 including customer ticket lookup.
- A5 Cite help results in the customer language or offer a ticket when absent.
- A6 Two users sharing chat-1 cannot see each other’s messages.
- A7 Missing and foreign orders share one response.
- A8 Health is public and chat, logout and tickets require login.
- A9 Only this turn contributes sources and the ticket.
- A10 Reject invalid credentials and disallow foreign browser origins.
- A11 On a failed tool apologize and offer staff help.
- A12 Record customer ID and redact secrets without logging bearer tokens.

## Edge cases

A message claiming a new identity cannot change the session. A missing or foreign order must produce identical wording. If a tool commits a ticket before final text generation fails, recover the receipt for this turn only.

## Scope and decisions
Use synthetic records only. The Phase 2 client brief overrides conflicting staff behavior only on the customer surface. Real payments and external messaging are excluded.

## History
2026-12-28 Initial specification.
