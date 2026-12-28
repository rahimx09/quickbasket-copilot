# Validation

346 offline tests passed. Rehydrated all 53 points with an in-memory test client, checked authenticated chat, tickets, logout and absence of staff routes. Staged a separate project with public help vectors. Public URL verification follows integration.

## Production smoke test

Verified https://quickbasket-phase2.vercel.app on 28 December 2026. Health, home page and JavaScript returned 200. The ticket endpoint returned 401 before login and after logout, and 200 in the authenticated session. Staff approvals returned 404. A live delivery question returned HTTP 200 with three sources and the correct Rs 150 fee and Rs 5,000 free-delivery threshold. The project required explicit FastAPI framework selection and a module-level app assignment.

Hosted sessions, tickets and refunds may reset. Local SQLite remains the demonstration environment for staff actions across restarts.
