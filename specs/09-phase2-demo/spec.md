# 09-phase2-demo

Status Checked

## Goal and user story
As a reviewer I want a separate live customer URL so the existing staff release stays available.

## Rules and acceptance criteria
- D1 The Phase 2 production alias belongs to quickbasket-phase2. The staff project and main remain unchanged.
- D2 With the demo flag enabled use temporary SQLite and in-memory Qdrant loaded from approved help vectors. Never contact Neon.
- D3 Without the flag the existing Vercel entrypoint remains compatible.
- D4 Serve only the customer interface. Keep the Gemini credential in a sensitive backend setting.
- D5 Verify health, login, own tickets, chat and logout and disclose resets.

## Edge cases
D3 Without the flag the existing Vercel entrypoint remains compatible.

D4 Serve only the customer interface. Keep the Gemini credential in a sensitive backend setting.

D5 Verify health, login, own tickets, chat and logout and disclose resets.

## Scope and decisions
Use synthetic records only. The Phase 2 client brief overrides conflicting staff behavior only on the customer surface. Real payments and external messaging are excluded.

## History
2026-12-28 Initial specification.
