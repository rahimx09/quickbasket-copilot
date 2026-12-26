# Tasks: LangSmith Tracing

- Plan: `specs/07-langsmith-tracing/plan.md`

> Commit this checked spec, plan, and task list before implementation. Tick tasks only after their checks pass.

- [x] 1 (LS1-LS8): Define synthetic-only opt-in scope, acceptance criteria, configuration, privacy boundaries, and evidence location | Files: `specs/07-langsmith-tracing/`, `specs/roadmap.md`, `specs/README.md`, `specs/tech_stack.md` | Done when: docs agree with the roadmap and current official tracing setup.
- [x] 2 (LS1-LS2): Document LangSmith environment configuration and ensure tracing defaults off | Files: `.env.example`, `README.md` | Done when: tracing can only be enabled deliberately and credentials remain local.
- [x] 3 (LS1, LS7): Disable LangSmith tracing for every automated test run | Files: `tests/conftest.py` | Done when: a local `.env` with tracing enabled cannot cause pytest to send traces.
- [x] 4 (LS1, LS7, LS8): Run the full offline suite and repository checks | Files: `specs/07-langsmith-tracing/validation.md` | Done when: tests pass without LangSmith or provider credentials.
- [x] 5 (LS9): Attach the application thread ID to trace metadata for every CLI/API/evaluation run | Files: `copilot/agent.py`, `copilot/api.py`, `copilot/cli.py`, `evals/run_evals.py`, `tests/test_tracing.py` | Done when: the shared config is used by every app/evaluation invocation and covered offline.
- [x] 6 (LS1, LS7-LS9): Re-run the offline test suite and repository checks | Files: `specs/07-langsmith-tracing/validation.md` | Done when: tests pass, pytest still forces tracing off, and the changed config is recorded truthfully.
- [x] 7 (LS9): Verify that root and nested runs inherit thread metadata | Files: configured private LangSmith workspace | Done when: both authorized synthetic traces show the same thread ID on root and child runs.
- [x] 8 (LS2-LS5): Capture one safe A01 block and one approved synthetic QB-1003/E-401 refund trace | Files: local `.env`, LangSmith workspace | Done when: both runs are visible in the configured private environment and refund rules remain unchanged.
- [ ] 9 (LS6): Save and review the two trace screenshots | Files: `specs/07-langsmith-tracing/evidence/`, `specs/07-langsmith-tracing/validation.md` | Done when: evidence contains no secrets, real PII, public links, or raw logs.
- [ ] Last (LS1-LS9): Inspect the full diff, record exact validation outcomes, commit, and push the feature branch | Files: all Phase 8 files | Done when: local checks pass and the branch is ready for the user's PR review; disclose if live-trace evidence is blocked by account setup.
