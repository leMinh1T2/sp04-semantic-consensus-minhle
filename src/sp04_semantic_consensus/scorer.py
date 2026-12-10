"""Deterministic, seeded semantic embedding and similarity scorer."""

from __future__ import annotations

import hashlib
import math
import re
from typing import Sequence

from .models import VoteJudgment

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def extract_features(text: str) -> list[tuple[str, float]]:
    """Extract normalized word unigrams and character 3-grams with weights."""
    tokens = _TOKEN_RE.findall(text.lower())
    features: list[tuple[str, float]] = []
    for token in tokens:
        features.append((f"w:{token}", 1.0))
        if len(token) >= 3:
            for idx in range(len(token) - 2):
                features.append((f"c3:{token[idx : idx + 3]}", 0.35))
    return features


def cosine_similarity(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
    """Compute cosine similarity between two equal-length vectors."""
    if len(vec_a) != len(vec_b):
        raise ValueError("Vectors must have equal dimension")
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return max(-1.0, min(1.0, dot / (norm_a * norm_b)))


class DeterministicSemanticScorer:
    """Deterministic seeded projection scorer over natural-language judgments."""

    VERSION = "0.1.0-seeded-projection"

    def __init__(self, seed: int = 42, dim: int = 128, projections_per_feature: int = 4) -> None:
        if dim <= 0:
            raise ValueError("dim must be positive")
        if projections_per_feature <= 0:
            raise ValueError("projections_per_feature must be positive")
        self.seed = seed
        self.dim = dim
        self.projections_per_feature = projections_per_feature

    def embed(self, text: str) -> tuple[float, ...]:
        """Embed text into an L2-normalized vector deterministically."""
        features = extract_features(text)
        if not features:
            return tuple(0.0 for _ in range(self.dim))

        vector = [0.0] * self.dim
        for feature, weight in features:
            for proj_idx in range(self.projections_per_feature):
                digest = hashlib.sha256(
                    f"{self.seed}:{feature}:{proj_idx}".encode("utf-8")
                ).digest()
                bucket = int.from_bytes(digest[:4], "big") % self.dim
                sign = 1.0 if (digest[4] & 1) == 0 else -1.0
                vector[bucket] += sign * weight

        norm = math.sqrt(sum(val * val for val in vector))
        if norm == 0.0:
            return tuple(0.0 for _ in range(self.dim))
        return tuple(val / norm for val in vector)

    def score_votes(
        self, votes: Sequence[VoteJudgment]
    ) -> tuple[dict[str, float], float]:
        """Score structured labels by semantic centrality of their judgment texts.

        Returns:
            Tuple of (normalized label scores in [0, 1], semantic confidence).
        """
        if not votes:
            raise ValueError("votes must be non-empty")

        if len(votes) == 1:
            only_label = votes[0].structured_label
            return ({only_label: 1.0}, 1.0)

        embeddings = [self.embed(vote.judgment_text) for vote in votes]
        raw_label_support: dict[str, float] = {}

        for i, vote_i in enumerate(votes):
            other_weight_sum = 0.0
            weighted_sim_sum = 0.0
            for j, vote_j in enumerate(votes):
                if i == j:
                    continue
                sim = max(0.0, cosine_similarity(embeddings[i], embeddings[j]))
                weighted_sim_sum += vote_j.weight * sim
                other_weight_sum += vote_j.weight

            centrality = (
                weighted_sim_sum / other_weight_sum if other_weight_sum > 0.0 else 0.0
            )
            label = vote_i.structured_label
            raw_label_support[label] = (
                raw_label_support.get(label, 0.0) + vote_i.weight * centrality
            )

        total_support = sum(raw_label_support.values())
        if total_support <= 0.0:
            zero_scores = {vote.structured_label: 0.0 for vote in votes}
            return (zero_scores, 0.0)

        normalized_scores = {
            label: round(score / total_support, 12)
            for label, score in raw_label_support.items()
        }
        top_confidence = max(normalized_scores.values())
        return (normalized_scores, top_confidence)
