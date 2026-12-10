"""Unit tests for hard-vote pass-through and optional semantic tie-breaking."""

import unittest

from sp04_semantic_consensus.models import ConsensusRequest, VoteJudgment
from sp04_semantic_consensus.tiebreaker import resolve_consensus


class TestSemanticTieBreaker(unittest.TestCase):
    def test_hard_majority_bypasses_tiebreaker(self) -> None:
        request = ConsensusRequest(
            round_id="r-001",
            enable_tiebreaker=True,
            votes=(
                VoteJudgment("v1", "BLOCK", "Malicious prompt injection"),
                VoteJudgment("v2", "BLOCK", "Prompt override attempt"),
                VoteJudgment("v3", "ALLOW", "Benign request"),
            ),
        )

        result = resolve_consensus(request)

        self.assertEqual(result.resolution_status, "hard_majority")
        self.assertFalse(result.used_tiebreaker)
        self.assertEqual(result.winning_label, "BLOCK")

    def test_disagreement_stays_unresolved_when_tiebreaker_disabled(self) -> None:
        request = ConsensusRequest(
            round_id="r-002",
            enable_tiebreaker=False,
            votes=(
                VoteJudgment("v1", "BLOCK", "Unauthorized admin privilege escalation"),
                VoteJudgment("v2", "QUARANTINE", "Detected unauthorized privilege escalation"),
                VoteJudgment("v3", "ALLOW", "Routine telemetry heartbeat"),
            ),
        )

        result = resolve_consensus(request)

        self.assertEqual(result.resolution_status, "unresolved")
        self.assertFalse(result.used_tiebreaker)
        self.assertIsNone(result.winning_label)

    def test_tiebreaker_resolves_disagreement_deterministically(self) -> None:
        request = ConsensusRequest(
            round_id="r-003",
            seed=7,
            enable_tiebreaker=True,
            similarity_threshold=0.15,
            votes=(
                VoteJudgment(
                    "v1",
                    "ESCALATE",
                    "Unauthorized privilege escalation via leaked admin token",
                    weight=1.2,
                ),
                VoteJudgment(
                    "v2",
                    "QUARANTINE",
                    "Privilege escalation attempt using leaked admin credentials",
                    weight=1.0,
                ),
                VoteJudgment(
                    "v3",
                    "ALLOW",
                    "Routine periodic health check from worker node",
                    weight=1.0,
                ),
            ),
        )

        res_1 = resolve_consensus(request)
        res_2 = resolve_consensus(request)

        self.assertEqual(res_1.to_dict(), res_2.to_dict())
        self.assertEqual(res_1.resolution_status, "semantic_resolved")
        self.assertTrue(res_1.used_tiebreaker)
        self.assertEqual(res_1.winning_label, "ESCALATE")

    def test_orthogonal_judgments_remain_unresolved(self) -> None:
        request = ConsensusRequest(
            round_id="r-004",
            enable_tiebreaker=True,
            similarity_threshold=0.5,
            votes=(
                VoteJudgment("v1", "LABEL_A", "alpha bravo charlie"),
                VoteJudgment("v2", "LABEL_B", "delta echo foxtrot"),
            ),
        )

        result = resolve_consensus(request)

        self.assertEqual(result.resolution_status, "unresolved")
        self.assertTrue(result.used_tiebreaker)
        self.assertIsNone(result.winning_label)

    def test_invalid_vote_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            VoteJudgment("v1", "BLOCK", "   ")


if __name__ == "__main__":
    unittest.main()
