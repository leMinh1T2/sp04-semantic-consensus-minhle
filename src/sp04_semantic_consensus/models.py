"""Data models and validation helpers for SP04 semantic consensus."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class VoteJudgment:
    """Single participant vote containing both a structured label and text judgment."""

    voter_id: str
    structured_label: str
    judgment_text: str
    weight: float = 1.0

    def __post_init__(self) -> None:
        if not self.voter_id.strip():
            raise ValueError("voter_id must be non-empty")
        if not self.structured_label.strip():
            raise ValueError("structured_label must be non-empty")
        if not self.judgment_text.strip():
            raise ValueError("judgment_text must be non-empty")
        if self.weight <= 0.0:
            raise ValueError("weight must be strictly positive")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "VoteJudgment":
        return cls(
            voter_id=str(data["voter_id"]),
            structured_label=str(data["structured_label"]),
            judgment_text=str(data["judgment_text"]),
            weight=float(data.get("weight", 1.0)),
        )


@dataclass(frozen=True)
class ConsensusRequest:
    """Input contract for resolving structured vote disagreements."""

    round_id: str
    votes: tuple[VoteJudgment, ...]
    seed: int = 42
    enable_tiebreaker: bool = True
    similarity_threshold: float = 0.15

    def __post_init__(self) -> None:
        if not self.round_id.strip():
            raise ValueError("round_id must be non-empty")
        if not self.votes:
            raise ValueError("votes must contain at least one vote")
        if not (0.0 <= self.similarity_threshold <= 1.0):
            raise ValueError("similarity_threshold must be between 0.0 and 1.0")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ConsensusRequest":
        raw_votes = data.get("votes")
        if not isinstance(raw_votes, list) or not raw_votes:
            raise ValueError("votes must be a non-empty list")
        return cls(
            round_id=str(data["round_id"]),
            votes=tuple(VoteJudgment.from_dict(item) for item in raw_votes),
            seed=int(data.get("seed", 42)),
            enable_tiebreaker=bool(data.get("enable_tiebreaker", True)),
            similarity_threshold=float(data.get("similarity_threshold", 0.15)),
        )


@dataclass(frozen=True)
class ConsensusResult:
    """Output contract returned by the consensus resolver."""

    round_id: str
    resolution_status: str
    used_tiebreaker: bool
    winning_label: str | None
    confidence: float
    seed: int
    scorer_version: str
    label_scores: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "round_id": self.round_id,
            "resolution_status": self.resolution_status,
            "used_tiebreaker": self.used_tiebreaker,
            "winning_label": self.winning_label,
            "confidence": self.confidence,
            "seed": self.seed,
            "scorer_version": self.scorer_version,
            "label_scores": dict(self.label_scores),
        }
