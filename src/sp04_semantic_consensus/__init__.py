"""SP04 Semantic Consensus package."""

from .evaluator import (
    LabelledDisagreementCase,
    StrategyMetrics,
    evaluate_cases,
    format_comparison_markdown,
    load_disagreement_cases,
)
from .models import ConsensusRequest, ConsensusResult, VoteJudgment
from .scorer import DeterministicSemanticScorer
from .tiebreaker import resolve_consensus

__all__ = [
    "ConsensusRequest",
    "ConsensusResult",
    "DeterministicSemanticScorer",
    "LabelledDisagreementCase",
    "StrategyMetrics",
    "VoteJudgment",
    "evaluate_cases",
    "format_comparison_markdown",
    "load_disagreement_cases",
    "resolve_consensus",
]
