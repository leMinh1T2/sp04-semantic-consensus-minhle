"""CLI entrypoint to evaluate hard vote vs SP04 semantic tie-breaker."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from sp04_semantic_consensus.evaluator import (
    evaluate_cases,
    format_comparison_json,
    format_comparison_markdown,
    load_disagreement_cases,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compare baseline hard vote against SP04 semantic tie-breaker."
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=ROOT_DIR / "data" / "disagreement_cases.json",
        help="Path to labelled disagreement cases JSON file.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Deterministic seed passed to the semantic scorer.",
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Output format for the comparison summary.",
    )
    args = parser.parse_args()

    cases = load_disagreement_cases(args.dataset)
    hard_metrics, semantic_metrics = evaluate_cases(cases, seed=args.seed)
    if args.format == "json":
        print(format_comparison_json([hard_metrics, semantic_metrics], seed=args.seed))
    else:
        print(format_comparison_markdown([hard_metrics, semantic_metrics]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
