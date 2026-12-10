# SP04 Design Document: Semantic Consensus (`[WP1, EXT]`)

## 1. Overview

In the permissioned blockchain consensus layer (QBFT + commit-reveal voting over agent outputs), participants submit structured decisions alongside natural-language justifications (`judgments`). Standard commit-reveal relies on exact matching of structured labels (**hard vote**). When structured votes split or tie, the round fails to reach consensus even if several voters express semantically equivalent reasoning.

**SP04** introduces a soft semantic layer above commit-reveal voting:
- Invoked **only** as an optional tie-breaker when structured hard voting does not yield a strict majority.
- Uses a **deterministic, seeded** embedding and similarity scorer so every node reproduces identical tie-breaker outcomes for a given input and seed.
- Evaluates tie-breaker accuracy and resolution coverage against baseline hard voting on labelled disagreement cases.

## 2. Scope & Non-Goals

- **In Scope:**
  - Deterministic, seeded judgment embedding and pairwise similarity scoring.
  - Optional tie-breaker integration adapter (flag-controlled: disabled = pure hard vote).
  - JSON Schema definitions for request/response contracts.
  - Labelled disagreement dataset and comparison table (`hard vote` vs `hard vote + semantic tie-breaker`).
- **Out of Scope (for SP04):**
  - Modifying core QBFT finality or commit-reveal cryptography.
  - Non-deterministic external LLM API calls inside the consensus tie-breaker path.

## 3. Architecture & Data Flow

```text
Commit-Reveal Revealed Votes (structured_label + judgment_text)
        │
        ▼
[1. Hard Vote Tally]
        │
        ├── Strict Majority (> 50% weight) ──► Return hard_majority (tie-breaker skipped)
        │
        └── Disagreement / Tie
                │
                ├── enable_tiebreaker = false ──► Return unresolved
                │
                └── enable_tiebreaker = true  ──► [2. Deterministic Seeded Scorer]
                                                        │
                                                        ▼
                                                  Compute embeddings & cosine similarity
                                                  Aggregate semantic support per label
                                                        │
                                                        ├── confidence >= threshold ──► semantic_resolved
                                                        └── confidence < threshold  ──► unresolved
```

## 4. Deterministic Seeded Scorer Design

Because consensus verification requires reproducibility across validators and testbed replays:
1. **Text Normalization:** Lowercase, collapse whitespace, extract alphanumeric word unigrams and character 3-grams.
2. **Seeded Projection:** Map each feature `(seed, feature)` via `SHA-256` into deterministic signed coordinates in $\mathbb{R}^d$ (default $d = 128$), avoiding Python's randomized `hash()`.
3. **L2 Normalization:** Normalize each judgment vector to unit length so dot product equals cosine similarity in $[-1, 1]$.
4. **Consensus Scoring:**
   - Compute pairwise cosine similarities between all submitted judgments.
   - For each candidate judgment $i$, compute its weighted mean similarity to all other judgments (clamped to $[0, 1]$) to measure semantic centrality.
   - Aggregate semantic support by `structured_label`, selecting the label with highest weighted semantic support.
   - **Tie-breaking within semantic scoring:** If top semantic support ties within floating-point tolerance, fall back to hard vote weight; if still tied across labels, return `unresolved` rather than picking arbitrarily.

## 5. Interface & Integration Plan

Draft JSON schemas are placed under `schemas/`:
- `schemas/semantic_consensus_request.schema.json`
- `schemas/semantic_consensus_response.schema.json`

Pending access to `phunghx/BlockChain`, these schemas will be mapped onto the official framework contracts and `labs/week06` (`agentchain.py`, `AlertConsensus.sol`, `ResponsePlaybook.sol`) and frozen at M1 alignment.

## 6. Evaluation Plan (W3–W4)

- Construct/curate labelled disagreement scenarios (e.g. near-duplicate reasoning with different label granularity, borderline confidence splits, noisy minority outlier).
- Compare:
  1. **Baseline Hard Vote** (`enable_tiebreaker = false`)
  2. **Hard Vote + SP04 Tie-breaker** (`enable_tiebreaker = true`)
- Report metrics in a comparison table: resolution rate, label accuracy vs ground truth, false resolution rate, and deterministic replay verification (via `SP38` once integrated).

## 7. Five-Week Plan

| Week | Milestone | Planned Deliverables |
| :--- | :--- | :--- |
| W1 | M1 | Design doc, draft JSON schemas, package skeleton, unit tests, CI green |
| W2 | — | Core deterministic seeded scorer refinements, evaluation dataset & comparison table prototype |
| W3 | M2 | Integration as optional tie-breaker on shared testbed (`SP37`) & WP1 integration test |
| W4 | M3 | Failure/attack tests (adversarial text, spam votes) and evaluation numbers (`SP38`) |
| W5 | M4 | Final verification, short paper, and presentation slides |
