# SP04: Semantic Consensus (`[WP1, EXT]`)

A soft semantic consensus layer above structured commit-reveal voting for permissioned LLM-agent governance.

## Problem Statement

When validators or agents submit structured votes via commit-reveal, strict equality on structured labels can stall when votes disagree or tie—even when the underlying textual judgments express closely aligned reasoning.

**SP04** addresses this by:
1. Embedding natural-language judgments using a **deterministic, seeded scorer**.
2. Computing semantic similarity across submitted judgments to form a soft consensus vote.
3. Acting as an **optional tie-breaker** only when hard structured voting fails to reach a clear majority.
4. Evaluating the tie-breaker against baseline hard voting on labelled disagreement cases.

## Repository Structure

```text
.
├── data/
│   └── disagreement_cases.json
├── docs/
│   └── design.md
├── schemas/
│   ├── semantic_consensus_request.schema.json
│   └── semantic_consensus_response.schema.json
├── scripts/
│   └── evaluate.py
├── src/
│   └── sp04_semantic_consensus/
│       ├── __init__.py
│       ├── evaluator.py
│       ├── models.py
│       ├── scorer.py
│       └── tiebreaker.py
├── tests/
│   ├── __init__.py
│   ├── test_evaluator.py
│   ├── test_scorer.py
│   └── test_tiebreaker.py
└── .github/workflows/
    └── ci.yml
```

## Running Tests & Evaluation

Requires Python 3.10+ (standard library only):

```bash
python -m unittest discover -s tests -t . -v
python scripts/evaluate.py --seed 42
```

## Integration Note

The schemas and adapter boundaries in this repository are Week 1 draft contracts. Once access to the main course repository (`phunghx/BlockChain`) is provisioned, these contracts will be aligned directly against the shared framework schemas and `labs/week06` reference implementation (`agentchain.py`, `AlertConsensus.sol`, `ResponsePlaybook.sol`).
