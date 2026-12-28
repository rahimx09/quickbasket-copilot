# 04-knowledge-base

Status Done

## Goal and user story
As a customer I want a relevant help section and its title so I can verify an answer.

## Rules and acceptance criteria
- K1 Given 20 Markdown pages, loading yields 20 titled documents.
- K2 Given a section over 800 characters, split with overlap and retain file, title, heading and source.
- K3 Index and search with the same embedding provider and dimension.
- K4 An empty cloud URL selects local Qdrant, otherwise use the named cloud collection.
- K5 Rebuilding twice replaces all points and prints identical page and chunk counts.
- K6 With four matches return only the best three in descending score order.
- K7 A best score below 0.6 yields no results.
- K8 An unavailable index yields an explicit error without raising.

## Edge cases

A section that exceeds 800 characters must retain its source after splitting. A search below the cutoff must return no text. If the provider fails while rebuilding, preserve the prior index until embedding succeeds.

## Scope and decisions
Use synthetic records only. The Phase 2 client brief overrides conflicting staff behavior only on the customer surface. Real payments and external messaging are excluded.

## History
2026-12-28 Initial specification.
