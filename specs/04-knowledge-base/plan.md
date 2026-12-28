# Implementation plan

Load and split documents in copilot/knowledge.py. Preserve heading provenance and cap size with a recursive splitter.
Embed before replacing the cosine collection. Add rebuild-index in copilot/cli.py.
Test HelpSearch with deterministic embeddings, memory Qdrant and a missing collection.

Run the focused pytest module offline first. Use injected dependencies and temporary storage. Run the regression suite before integration. Review the branch diff for credentials and generated data.

## Verification

| Given | When | Expected evidence |
|---|---|---|
| Twenty supplied files | Load, split and rebuild twice | Twenty pages and 53 chunks with stable IDs |
| The same text as an indexed chunk | Search with deterministic embeddings | Top cosine score above 0.99 |
| No collection | Search for delivery | Empty results with a clear error |
| A Lahore shop question | Search at the calibrated 0.68 threshold | No match at the measured 0.673 score |
