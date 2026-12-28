# Implementation plan

Add an explicit demo factory and stage the web assets under frontend for the existing Vercel bundle rule.
Export local Qdrant points from a completed index into an isolated deployment directory, excluding local runtime files and credentials.
Run offline deployment tests, verify GitHub CI and smoke test the public alias.

Run the focused pytest module offline first. Use injected dependencies and temporary storage. Run the regression suite before integration. Review the branch diff for credentials and generated data.

## Verification

Validate the new production alias with an authenticated request and verify logout revokes the bearer token.
