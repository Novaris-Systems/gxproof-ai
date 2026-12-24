# ADR 0001 — Copy the AeroProof engine now; extract a shared package later

**Status:** proposed in the M1 pull request, for the owner's decision
**Date:** 2026-12-12
**Decides:** the M1 open question "copy AeroProof engine vs shared package"

## Context

GxProof AI is the second vertical in the "Proof" series. The first, AeroProof AI (repository `Novaris-Systems/aeroproof-ai`, through M3 at commit `4e4e560`, 2026-12-10), already has the parts GxProof needs: retrieval with citations, a workflow runner, an approval gate, an append-only audit log and an evaluation harness. A third vertical, YantraProof AI, is approved and will reuse the same engine.

Two options:

1. **Copy** the modules into this repository, with a note of where each came from.
2. **Extract** them into a shared package (for example `proof-engine`) that AeroProof, GxProof and YantraProof all depend on.

## Decision

Copy, for now. Revisit when YantraProof starts its M1.

## Reasons

1. **Visibility does not line up.** AeroProof is a private repository; GxProof is to be public. A public repository cannot depend on a private package that people cloning it cannot install. Extracting would first require deciding to publish the engine, which is the owner's call and a bigger step than this milestone.
   *Update 2026-12-24:* AeroProof was made public on 2026-12-15, so this reason no longer holds. The decision still stands on reasons 2 and 3; condition (a) under "When to revisit" is now met.
2. **Two cases are not enough to see the right seams.** GxProof already needs things AeroProof did not: CSV records cited by their own identifiers, a source-kind filter, identifier-aware ranking and heading weighting. Designing a shared interface from two examples tends to bake in the first one's assumptions. YantraProof will be the third example.
3. **One milestone per pull request stays reviewable.** With a shared package, a GxProof milestone would also need a release of the package and a version bump in AeroProof — two or three coordinated pull requests instead of one.

## Costs and how they are contained

- **Duplicated fixes.** A bug fixed in one copy must be fixed in the other. Each copied module carries a header naming its source file and the AeroProof commit, and states whether it was changed, so a fix can be traced across.
- **Drift.** The table below is the register of what was copied in M1. M2 will add `workflow`, `approvals` and `audit`; M3 will add `evaluate`. Each addition updates this table.

| GxProof module | Source in aeroproof-ai @ 4e4e560 | Status |
|---|---|---|
| `gxproof/chunking.py` | `aeroproof/chunking.py` | Code unchanged |
| `gxproof/embeddings.py` | `aeroproof/embeddings.py` | Code unchanged |
| `gxproof/glossary.py` | `aeroproof/glossary.py` | Code unchanged; glossary data is new |
| `gxproof/config.py` | `aeroproof/config.py` | Adapted: `GXPROOF_` prefix, data directory, retrieval options |
| `gxproof/store.py` | `aeroproof/store.py` | Adapted: source kind, record-keyed chunk ids, kind filter, identifier boost |
| `gxproof/ingest.py` | `aeroproof/ingest.py` | Adapted: several source kinds, CSV records, heading weight |
| `gxproof/retrieve.py` | `aeroproof/retrieve.py` | Adapted: kind filter, identifier extraction |
| `gxproof/llm.py` | `aeroproof/llm.py` | Adapted: Quality Unit system prompt |
| `gxproof/rag.py` | `aeroproof/rag.py` | Adapted: kind and record id in references, invalid-citation check |
| `gxproof/cli.py` | `aeroproof/cli.py` | Adapted: M1 commands only |
| `gxproof/records.py`, `gxproof/sample_check.py` | — | New |

## When to revisit

At YantraProof M1, decide alongside its brief's identical open question. Extraction becomes the better choice if (a) the owner is willing to make the engine public or all three repositories share one visibility, and (b) the three copies have converged on the same store, ingest and retrieval interfaces. Candidates that look generic already: `chunking`, `embeddings`, `glossary`, `store`, and the approval gate and audit log.
