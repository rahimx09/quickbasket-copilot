# specs folder

Each feature gets its own folder with a specification, implementation plan,
task list, and validation record:

```
specs/
  01-store-tools/
    spec.md       WHAT we build and WHY (rules, acceptance criteria)
    plan.md       HOW we build it (files, functions, tests)
    tasks.md      Small steps in order, each with a check
    validation.md Evidence of tests and acceptance checks
  02-agent-logs/
  03-guardrails/
  04-triage/
  05-backend-api/
  06-frontend/
  07-langsmith-tracing/
  08-github-actions/
  09-neon-vercel-deploy/
```

- `_templates/` has empty files to copy.
- `_example-library-loans/` shows filled files for a different app. Use it to see the level of detail. Do not copy it.
