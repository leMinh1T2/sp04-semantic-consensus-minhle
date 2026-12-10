"""Unit tests for the deterministic seeded semantic scorer."""

import unittest

from sp04_semantic_consensus.models import VoteJudgment
from sp04_semantic_consensus.scorer import DeterministicSemanticScorer, cosine_similarity


class TestDeterministicSemanticScorer(unittest.TestCase):
    def test_embeddings_are_deterministic_for_same_seed(self) -> None:
        text = "Unauthorized privilege escalation detected via admin token."
        scorer_a = DeterministicSemanticScorer(seed=101, dim=128)
        scorer_b = DeterministicSemanticScorer(seed=101, dim=128)

        vec_a = scorer_a.embed(text)
        vec_b = scorer_b.embed(text)

        self.assertEqual(vec_a, vec_b)
        self.assertEqual(len(vec_a), 128)

    def test_different_seeds_produce_distinct_projections(self) -> None:
        text = "Suspicious outbound exfiltration detected on gateway."
        vec_seed_1 = DeterministicSemanticScorer(seed=1).embed(text)
        vec_seed_2 = DeterministicSemanticScorer(seed=2).embed(text)

        self.assertNotEqual(vec_seed_1, vec_seed_2)

    def test_related_judgments_score_higher_than_unrelated_ones(self) -> None:
        scorer = DeterministicSemanticScorer(seed=42, dim=128)
        v_sec_1 = scorer.embed("Unauthorized privilege escalation on admin session")
        v_sec_2 = scorer.embed("Detected admin privilege escalation attempt")
        v_benign = scorer.embed("Scheduled backup completed without errors")

        sim_related = cosine_similarity(v_sec_1, v_sec_2)
        sim_unrelated = cosine_similarity(v_sec_1, v_benign)

        self.assertGreater(sim_related, sim_unrelated)

    def test_score_votes_favors_semantic_cluster(self) -> None:
        scorer = DeterministicSemanticScorer(seed=42)
        votes = [
            VoteJudgment("v1", "BLOCK", "Unauthorized admin privilege escalation attempt"),
            VoteJudgment("v2", "QUARANTINE", "Detected privilege escalation with unauthorized token"),
            VoteJudgment("v3", "ALLOW", "Routine heartbeat telemetry from healthy worker"),
        ]

        scores, confidence = scorer.score_votes(votes)

        self.assertGreater(confidence, 0.0)
        self.assertLess(scores["ALLOW"], scores["BLOCK"])
        self.assertLess(scores["ALLOW"], scores["QUARANTINE"])


if __name__ == "__main__":
    unittest.main()
