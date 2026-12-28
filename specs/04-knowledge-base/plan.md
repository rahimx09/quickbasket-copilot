# Implementation plan

Load and split documents in copilot/knowledge.py. Preserve heading provenance and cap size with a recursive splitter.
Embed before replacing the cosine collection. Add rebuild-index in copilot/cli.py.
Test HelpSearch with deterministic embeddings, memory Qdrant and a missing collection.

Run the focused pytest module offline first. Use injected dependencies and temporary storage. Run the regression suite before integration. Review the branch diff for credentials and generated data.
