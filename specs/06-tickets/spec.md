# 06-tickets

Status Checked

## Goal and user story
As a customer I want one tracked issue and a clear refund decision. Staff need to review larger claims.

## Rules and acceptance criteria
- X2 T8 Pay eligible lines up to Rs 1000. Route Rs 1001 and above for review. Reject ineligible lines.
- X3 T1 Restart with the same SQLite file and retain tickets and one payment per item.
- T2 Require 1–200 summary characters, mask chat history and cap it at 500.
- T3 Enforce the client transition table including final closure.
- T4 T5 Safety outranks legal and a request for a person. Match all ten phrases ignoring spaces and case.
- X4 T6 Run triage and retain the higher priority. Keep the ticket on triage failure.
- T7 Repeated active issues for an order or an orderless reason append notes.
- T9 Confirm the ticket number, status and 24-hour response.
- T10 Hide notes and other users’ tickets.
- T11 List urgent first then oldest. Reply, update or decide a refund after checking rules again.
- T12 Log escalation, ticket creation and updates, refund requests and payments.
- T13 Customer requests cannot decide tickets.

## Edge cases
T11 List urgent first then oldest. Reply, update or decide a refund after checking rules again.

T12 Log escalation, ticket creation and updates, refund requests and payments.

T13 Customer requests cannot decide tickets.

## Scope and decisions
Use synthetic records only. The Phase 2 client brief overrides conflicting staff behavior only on the customer surface. Real payments and external messaging are excluded.

## History
2026-12-28 Initial specification.
