"""Evaluation helpers comparing baseline hard vote against SP04 tie-breaker."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

from .models import ConsensusRequest, VoteJudgment
from .scorer import DeterministicSemanticScorer
from .tiebreaker import resolve_consensus


@dataclass(frozen=True)
class LabelledDisagreementCase:
    """Single labelled test case for evaluating hard vote vs semantic tie-breaker."""

    case_id: str
    description: str
    expected_label: str | None
    votes: tuple[VoteJudgment, ...]
    similarity_threshold: float = 0.15

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "LabelledDisagreementCase":
        raw_votes = data.get("votes")
        if not isinstance(raw_votes, list) or not raw_votes:
            raise ValueError(f"Case {data.get('case_id')} must have a non-empty votes list")
        expected = data.get("expected_label")
        return cls(
            case_id=str(data["case_id"]),
            description=str(data.get("description", "")),
            expected_label=None if expected is None else str(expected),
            votes=tuple(VoteJudgment.from_dict(v) for v in raw_votes),
            similarity_threshold=float(data.get("similarity_threshold", 0.15)),
        )


@dataclass(frozen=True)
class StrategyMetrics:
    """Aggregate evaluation metrics for one consensus strategy."""

    strategy: str
    total_cases: int
    resolved_cases: int
    correct_cases: int
    incorrect_cases: int
    unresolved_cases: int

    @property
    def resolution_rate(self) -> float:
        return self.resolved_cases / self.total_cases if self.total_cases else 0.0

    @property
    def accuracy(self) -> float:
        return self.correct_cases / self.total_cases if self.total_cases else 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "strategy": self.strategy,
            "total_cases": self.total_cases,
            "resolved_cases": self.resolved_cases,
            "resolution_rate": round(self.resolution_rate, 4),
            "correct_cases": self.correct_cases,
            "incorrect_cases": self.incorrect_cases,
            "unresolved_cases": self.unresolved_cases,
            "accuracy": round(self.accuracy, 4),
        }


def load_disagreement_cases(path: str | Path) -> list[LabelledDisagreementCase]:
    """Load labelled disagreement cases from a JSON file."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, list) or not raw:
        raise ValueError("Disagreement cases JSON must be a non-empty array")
    return [LabelledDisagreementCase.from_dict(item) for item in raw]


def _evaluate_strategy(
    cases: Sequence[LabelledDisagreementCase],
    *,
    strategy_name: str,
    enable_tiebreaker: bool,
    seed: int,
) -> StrategyMetrics:
    scorer = DeterministicSemanticScorer(seed=seed) if enable_tiebreaker else None
    resolved = 0
    correct = 0
    incorrect = 0
    unresolved = 0

    for case in cases:
        req = ConsensusRequest(
            round_id=case.case_id,
            votes=case.votes,
            seed=seed,
            enable_tiebreaker=enable_tiebreaker,
            similarity_threshold=case.similarity_threshold,
        )
        res = resolve_consensus(req, scorer=scorer)
        if res.winning_label is None:
            unresolved += 1
            if case.expected_label is None:
                correct += 1
        else:
            resolved += 1
            if res.winning_label == case.expected_label:
                correct += 1
            else:
                incorrect += 1

    return StrategyMetrics(
        strategy=strategy_name,
        total_cases=len(cases),
        resolved_cases=resolved,
        correct_cases=correct,
        incorrect_cases=incorrect,
        unresolved_cases=unresolved,
    )


def evaluate_cases(
    cases: Sequence[LabelledDisagreementCase],
    seed: int = 42,
) -> tuple[StrategyMetrics, StrategyMetrics]:
    """Evaluate baseline hard vote and hard vote + SP04 tie-breaker on the same cases."""
    hard_metrics = _evaluate_strategy(
        cases,
        strategy_name="Hard Vote (baseline)",
        enable_tiebreaker=False,
        seed=seed,
    )
    semantic_metrics = _evaluate_strategy(
        cases,
        strategy_name="Hard Vote + SP04 Tie-breaker",
        enable_tiebreaker=True,
        seed=seed,
    )
    return hard_metrics, semantic_metrics


def format_comparison_markdown(metrics_list: Sequence[StrategyMetrics]) -> str:
    """Format strategy metrics into a Markdown comparison table."""
    lines = [
        "| Strategy | Cases | Resolved | Resolution Rate | Correct | Incorrect | Accuracy |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for m in metrics_list:
        lines.append(
            f"| {m.strategy} | {m.total_cases} | {m.resolved_cases} | "
            f"{m.resolution_rate:.1%} | {m.correct_cases} | {m.incorrect_cases} | {m.accuracy:.1%} |"
        )
    return "\n".join(lines)


def format_comparison_json(metrics_list: Sequence[StrategyMetrics], seed: int) -> str:
    """Format strategy metrics as deterministic JSON for downstream reporting."""
    payload = {
        "seed": seed,
        "results": [m.to_dict() for m in metrics_list],
    }
    return json.dumps(payload, indent=2)
