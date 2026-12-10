"""Hard-vote tallying with optional SP04 semantic tie-breaker layer."""

from __future__ import annotations

from .models import ConsensusRequest, ConsensusResult
from .scorer import DeterministicSemanticScorer

_EPSILON = 1e-12


def _tally_hard_votes(request: ConsensusRequest) -> tuple[dict[str, float], float]:
    weights: dict[str, float] = {}
    for vote in request.votes:
        weights[vote.structured_label] = weights.get(vote.structured_label, 0.0) + vote.weight
    total_weight = sum(weights.values())
    return weights, total_weight


def resolve_consensus(
    request: ConsensusRequest,
    scorer: DeterministicSemanticScorer | None = None,
) -> ConsensusResult:
    """Resolve consensus using structured hard vote first, then optional semantic tie-breaker."""
    hard_weights, total_weight = _tally_hard_votes(request)
    hard_shares = {
        label: round(weight / total_weight, 12)
        for label, weight in hard_weights.items()
    }

    for label, weight in hard_weights.items():
        if weight > total_weight / 2.0:
            return ConsensusResult(
                round_id=request.round_id,
                resolution_status="hard_majority",
                used_tiebreaker=False,
                winning_label=label,
                confidence=round(weight / total_weight, 12),
                seed=request.seed,
                scorer_version="hard-vote-only",
                label_scores=hard_shares,
            )

    if not request.enable_tiebreaker:
        return ConsensusResult(
            round_id=request.round_id,
            resolution_status="unresolved",
            used_tiebreaker=False,
            winning_label=None,
            confidence=round(max(hard_weights.values()) / total_weight, 12),
            seed=request.seed,
            scorer_version="hard-vote-only",
            label_scores=hard_shares,
        )

    active_scorer = scorer or DeterministicSemanticScorer(seed=request.seed)
    label_scores, confidence = active_scorer.score_votes(request.votes)

    if confidence <= 0.0 or confidence < request.similarity_threshold:
        return ConsensusResult(
            round_id=request.round_id,
            resolution_status="unresolved",
            used_tiebreaker=True,
            winning_label=None,
            confidence=confidence,
            seed=active_scorer.seed,
            scorer_version=active_scorer.VERSION,
            label_scores=label_scores,
        )

    top_score = max(label_scores.values())
    top_labels = [
        label
        for label, score in label_scores.items()
        if abs(score - top_score) <= _EPSILON
    ]

    if len(top_labels) > 1:
        max_hard = max(hard_weights[label] for label in top_labels)
        top_labels = [
            label
            for label in top_labels
            if abs(hard_weights[label] - max_hard) <= _EPSILON
        ]

    if len(top_labels) != 1:
        return ConsensusResult(
            round_id=request.round_id,
            resolution_status="unresolved",
            used_tiebreaker=True,
            winning_label=None,
            confidence=confidence,
            seed=active_scorer.seed,
            scorer_version=active_scorer.VERSION,
            label_scores=label_scores,
        )

    return ConsensusResult(
        round_id=request.round_id,
        resolution_status="semantic_resolved",
        used_tiebreaker=True,
        winning_label=top_labels[0],
        confidence=confidence,
        seed=active_scorer.seed,
        scorer_version=active_scorer.VERSION,
        label_scores=label_scores,
    )
