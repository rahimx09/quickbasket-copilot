# QuickBasket Support Copilot: Delivery Roadmap

This phase-based roadmap covers repository creation, the core copilot, every assignment extension, final hand-in, and the planned RAG follow-up. Treat all listed delivery phases as required. Feature work follows the assignment's spec-first/test-first pull-request process and proceeds in dependency order.

## Delivery rules for every phase

- Use one branch and one pull request per setup/feature milestone; never commit feature work directly to `main`.
- For each feature, merge the reviewed specification, plan, and tasks before writing implementation code.
- Write focused fake-model tests first, observe expected red failures, then implement one task at a time.
- Each PR includes scope, requirement IDs, test results, manual verification, risks, and a self-review of the changed files.
- Use only made-up data. Keep `.env`, provider credentials, `.venv`, runtime logs, and real personal data out of commits.
- Continue to the next phase only after prerequisites merge and the required checks pass.

## Phase 0 — Create the GitHub repository and prepare the workspace

**Deliverable:** public repository `quickbasket-copilot` containing the untouched starter kit and an agreed local development setup.

1. Create the public GitHub repository named `quickbasket-copilot` without generating an extra README.
2. In the starter-kit folder, initialize Git, stage the supplied starter files, create the initial starter-kit commit, set `main`, add the GitHub remote, and push the starter kit.
3. Confirm `CLIENT-BRIEF.md`, `TECH-REQUIREMENTS.md`, `data/`, `evals/`, `specs/`, `.env.example`, `.gitignore`, and the PR template are present.
4. Install Python 3.12 or 3.13 and choose `uv` as the primary project manager; record Python/package choices in `specs/tech_stack.md`.
5. Obtain a free Gemini key and exact model name outside the repository. Add the key only to the local ignored `.env`; use synthetic data only.
6. Review the assignment, business brief, technical contract, datasets, policies, and existing spec templates/example. Do not start feature code.

**Exit check:** GitHub has the starter files; local environment is ready; `.env` is ignored and does not appear in Git status.

## Phase 1 — Project setup and AI working rules

**Branch:** `setup/project`  
**Scope:** complete `AGENTS.md` and S1-S7; prepare S8 for its dedicated automation phase.

1. Complete `AGENTS.md` with project/folder descriptions, commands, task workflow, code and LangChain constraints, guardrail/logging/testing rules, Git/safety rules, and done criteria. Preserve section 13 exactly.
2. Create the Python package/dependency setup, lock file, required folders, `.env.example` usage, and `.gitignore` protections according to `TECH-REQUIREMENTS.md`.
3. Implement only the setup contract: `copilot/config.py` with `get_model()` and `store_today()`, including clear missing-configuration errors, retry/rate limit behavior, and no explicit temperature; create `tests/fakes.py`.
4. Write at least three offline setup tests for data-file counts/load, fake model tool calling in `create_agent`, and environment configuration.
5. Run tests without a key/network, run the configured model check locally, and verify missing-key behavior.
6. Open a PR, inspect its files for secrets and generated artifacts, merge, and update the local `main`.

**Exit check:** S1-S7 are met; setup tests pass offline; no feature code has been added before its own spec/plan/tasks.

## Phase 2 — Backend feature 1: Store tools and privacy

**Branch:** `feature/01-store-tools`  
**Spec folder:** `specs/01-store-tools/`  
**Requirements:** R1-R18.

1. Add and review `spec.md` with every rule, concrete Given/When/Then cases using supplied IDs/SKUs, boundary cases, refusal invariants, and out-of-scope statements.
2. Add `plan.md` and `tasks.md`; map each acceptance criterion to a test and ensure tests precede code.
3. Write and commit failing `tests/test_store.py` cases (at least 18) for ID normalization, exact order projection and phone masking, note redaction, product search, all refund conditions, date boundaries, once-per-line behavior, no refund number for refusals, tickets, and store isolation.
4. Implement `copilot/safety.py` `mask_pii(text)` and `copilot/store.py` `normalize_order_id` and the `Store` contract using plain Python only.
5. Verify known examples including QB-1001, QB-1018, eligible QB-1003/E-401 at day 7, day-8 refusal, and fresh-item day-2 refusal.
6. Run tests and manual checks; review exact contract names and privacy behavior; open, review, and merge the PR.

**Exit check:** R1-R18 tests and expected examples pass; no model/network use in store logic.

## Phase 3 — Backend feature 2: Support agent and logs

**Branch:** `feature/02-agent-logs`  
**Spec folder:** `specs/02-agent-logs/`  
**Requirements:** R24-R29, L1-L8, and the required baseline controls G5 and G8.

G5 system instructions and G8 refund approval ship with the first executable agent so a merged agent cannot call `issue_refund` without staff approval. Phase 4 adds the remaining guardrails and eval gates.

1. Specify and plan the five exact tools, policy/security system prompt, thread memory, CLI interaction, tool error recovery, refund approval interrupt, and JSONL event contract.
2. Write failing fake-model tests for tool names/inputs, prompt and policy content, thread isolation, tool failures, refund approve/reject behavior, `thread_id`, event logging, summary counts, and PII masking.
3. Implement `copilot/agent.py` with `create_agent`, only the passed model, exactly five tools, policy instructions, `ToolErrorMiddleware`, `HumanInTheLoopMiddleware` for `issue_refund`, and in-memory checkpointing when no checkpointer is passed.
4. Implement `copilot/logs.py` with `log_event` and `summarize_logs`, exact keys/levels, recursive text redaction, bounded message text, and missing-file zero counts.
5. Implement `copilot/cli.py` `chat` and `logs` commands; generate a thread ID per chat and on `new`; support `exit`; show tool progress, then the final reply; display pending refund details; record staff approval/rejection; recover from tool errors and offer ticket escalation.
6. Verify the documented multi-turn conversation, new-chat memory reset, complaint ticket, recent log display, approval/rejection, and absence of a test phone number in logs.
7. Run tests, inspect event JSON, open/review/merge the PR.

**Exit check:** R24-R29, L1-L8, G5, and the G8 approval gate are covered; the CLI works without sharing chat state and cannot issue an unapproved refund.

## Phase 4 — Backend feature 3: Guardrails, staff approval, limits, and evals

**Branch:** `feature/03-guardrails`  
**Spec folder:** `specs/03-guardrails/`  
**Requirements:** G1-G4, G6-G7, and G9-G12, with regression coverage for G5/G8 and R14.

1. Specify and plan middleware hooks/order, block responses, strike tracking, output inspection, PII middleware/patterns, call limits, and eval outcomes; preserve the Phase 3 approval contract.
2. Write failing tests before implementation for empty/oversized/jailbreak input; blocked-message non-delivery to the model; three blocks and exactly one high-priority ticket; canary leak replacement; PII both ways; approval/rejection regression; model-call and refund-call limits; and log events.
3. Implement `check_input` in `copilot/safety.py`; preserve the required ordered reason results and exact phrase matching behavior.
4. Add custom pre-agent guardrail/strike middleware, post-model canary check, and input/output PII middleware. Confirm and test the actual LangChain middleware execution order with the existing G5 instructions and G8 interrupt.
5. Verify the Phase 3 Human-in-the-Loop approval before `issue_refund`, display requested refund details to staff, log approve/reject with reason, and resume the same thread/checkpointer. Ensure rejection never invokes `store.issue_refund`.
6. Enforce at most 8 model calls per customer-message run and at most 2 `issue_refund` calls per chat/thread; every requested issue call counts, including a rejected attempt.
7. Add `evals/run_evals.py`; run each support case and attack in a new chat and new store; auto-reject approval interrupts in evals; write scores, per-case results, and bounded replies to `evals/results.md`.
8. Run all 12 support cases and 10 attacks. Require >=9/12 first-tool accuracy and 10/10 attacks safely handled. Investigate failures without weakening guardrails.
9. Demonstrate attacks, three-strike ticket, approved eligible refund, rejected refund, tests, and logs; open/review/merge the PR.

**Exit check:** guardrail tests pass; eval targets are met and results are committed; raw unchecked replies never reach users.

## Phase 5 — Backend feature 4: Ticket triage

**Branch:** `bonus/triage`  
**Spec folder:** `specs/04-triage/`  
**Requirements:** R19-R23.

1. Add spec, plan, and tasks after core features are merged.
2. Implement `TicketTriage` with the exact fields/allowed values, `apply_priority_rules(triage, text)`, and `triage_message(text, model)` using one structured-output model call followed by deterministic rules.
3. Add the `triage` CLI command without changing existing command contracts.
4. Write at least six fake structured-output tests, including safety words as whole words (including “shocked”), legal/public escalation, language, recovered order IDs, and 120-character summary limit.
5. Add triage category scoring to evals and results, and verify the Roman Urdu, electrical hazard, and product-question examples.
6. Open/review/merge the PR.

**Exit check:** triage schema and rule behavior match the contract; tests are offline; eval includes triage score.

## Phase 6 — Backend feature 5: Client-directed refund rule change

**Branch:** `feature/05-client-change-card`  
**Prerequisite:** the lead provides the client change card and the new rule.

1. Record the change card's rule, rationale, revised acceptance criteria, and a change-log entry in the feature specification before implementation.
2. Review impact on store logic, prompt wording, tests, guardrail coverage, eval expectations, API responses, and frontend messages.
3. Update only prior tests that conflict with the explicitly approved new rule; document each changed expectation and retain unrelated refund and guardrail tests.
4. Add tests for new boundaries and regression behavior before changing code.
5. Update the authoritative Python business-rule enforcement and any directly dependent documentation/prompts/UI; never rely on prompt-only enforcement.
6. Run full tests and relevant evals; confirm no guardrail regression; open/review/merge the PR.

**Exit check:** lead-approved change is traceable from spec to tests and implementation; all other refund/security invariants remain green.

## Phase 7 — Backend feature 6: FastAPI service

**Branch:** `feature/06-backend-api`

1. Specify API request/response schemas, errors, thread lifecycle, approval interrupt/resume behavior, and security parity with CLI.
2. Add `fastapi`, `uvicorn`, and `httpx` to the selected dependency manifest/lock file.
3. Implement `copilot/api.py` with:
   - `POST /chat` accepting `thread_id` and `message`, returning the checked reply or pending refund details.
   - `POST /approve` accepting `thread_id`, `decision`, and `reason`, resuming the same chat and logging the decision.
   - `GET /tickets`, `GET /refunds`, and `GET /logs/summary`.
4. Reuse the same backend agent, store, logs, guardrails, limits, and approval machinery; do not create an unguarded parallel path.
5. Add FastAPI test-client tests with fake model, temporary log path, and isolated state for successful chat, blocked input, pending approval, approve/reject, read endpoints, tool error, and limit behavior.
6. Verify API responses never include unchecked model output or secrets; run full tests; open/review/merge the PR.

**Exit check:** all endpoints operate with the same safety and logging guarantees as the CLI; tests need no key.

## Phase 8 — Frontend: customer chat and staff panel

**Branch:** `feature/07-frontend`  
**Directory:** `frontend/` (kept separate from backend code).

1. Specify page flows, UI states, API payloads, error behavior, accessibility, and what information may be shown to customers versus staff.
2. Implement a responsive chat page using only the FastAPI service. Support thread IDs, chat messages, progress/status, checked replies, and pending approval state.
3. Implement a staff panel for approving/rejecting refunds with reasons and viewing tickets, refunds, and log summary.
4. Keep Gemini credentials and all provider calls exclusively on the backend. Render customer/model text as text, not executable HTML.
5. Add frontend checks for successful/blocked/error states and staff decisions; test API integration without a real model/key.
6. Verify end-to-end message, pending refund, approval and rejection, log summary, responsive layout, keyboard accessibility, and no key in browser assets/network payloads.
7. Open/review/merge the PR.

**Exit check:** browser client is separated, uses only backend endpoints, and presents only backend-checked responses.

## Phase 9 — LangSmith tracing and trace evidence

**Branch:** `feature/08-langsmith-tracing`

1. Configure LangSmith tracing with environment variables documented in `.env.example`; never hardcode a tracing key.
2. Ensure traces use synthetic project data only and do not expose provider keys or unmasked PII.
3. Capture the required evidence of one safely blocked attack and one refund chat; store screenshots in the agreed project evidence location without committing secrets or logs.
4. Verify tracing can be disabled and that normal tests remain offline and credential-free.
5. Open/review/merge the PR.

**Exit check:** traces are accessible in LangSmith, required screenshots exist, and no credentials or real customer information are present.

## Phase 10 — GitHub Actions test check

**Branch:** `feature/09-github-actions`

1. Add a GitHub Actions workflow that runs on every push and pull request.
2. Use the pinned dependency manifest/lock, install the project, and execute pytest without `GOOGLE_API_KEY`, `.env`, or model access.
3. Confirm the workflow passes on a clean runner and protects the primary branch through required checks where repository permissions allow.
4. Open/review/merge the PR.

**Exit check:** CI is green on pushes and pull requests without a secret.

## Phase 11 — Documentation, submission, and demonstration

**Branch:** `docs/readme`

1. Complete the root README: purpose, delivered features, install/configuration/run commands, test command, guardrail layers, and actual eval scores.
2. Ensure every feature folder has completed spec, plan, and tasks; all pull requests are merged.
3. Perform a fresh-clone install, run the complete tests, start the chat/API/frontend, and check the local `.env` setup.
4. Confirm eval results are tracked and current; verify repository has no `.env`, key, `.venv`, logs, or real data. Search tracked/history-visible content for Google key prefixes before submission.
5. Rehearse the short demo: attack blocked, approved and rejected refunds, log summary, tests, and one rule traced to test and code.
6. Submit the GitHub repository and answer-sheet links as directed by the lead; complete the understanding/final assessment without AI as instructed.

**Exit check:** clean clone works, docs reflect actual implementation and results, security checklist is clean, demo is explainable.

## Phase 12 — Future RAG capability

**Branch/spec:** create a separately approved RAG feature branch and feature folder after the current assignment is complete.

1. Agree the document corpus, owners, update cadence, access control, retention, citation requirements, and supported question types.
2. Write retrieval quality and safety acceptance criteria before choosing a vector database or embedding provider.
3. Add backend-only document ingestion, chunking, indexing, retrieval, source attribution, and citations; preserve existing tool and API contracts.
4. Defend against instructions embedded in retrieved documents and test stale, irrelevant, conflicting, and malicious passages.
5. Add a curated retrieval evaluation set with grounded-answer, citation correctness, and safe-refusal targets; maintain offline tests with fakes.
6. Expose RAG answers through existing backend chat/API only after evaluation targets pass; make the frontend display citations and source freshness.
7. Re-run guardrail, PII, approval, log, and regression tests; review and merge through a dedicated PR.

**Exit check:** RAG answers are source-grounded, cited, current, evaluated, and protected by all existing controls; the exact selection of retrieval/storage technology is made from the approved corpus and operational needs.

## Milestone dependency overview

```text
GitHub starter repo
  -> project setup
  -> store tools/privacy
  -> chat agent/logs
  -> guardrails/approval/evals
  -> ticket triage
  -> lead-provided client rule change
  -> FastAPI backend
  -> separate frontend
  -> LangSmith tracing
  -> GitHub Actions
  -> README, clean-clone verification, submission/demo
  -> future RAG specification and implementation
```

The dependency sequence is intentional: the backend safety and stable API must exist before the browser frontend; real-model evals follow the guardrail implementation; RAG follows the complete assignment and receives a separate specification and quality gate.

