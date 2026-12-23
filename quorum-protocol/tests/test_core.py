"""Slice A tests: Shamir sharing, approval workflow, simulation.

RESEARCH TOY -- these tests verify the toy model's rules and the
simulation's stated tradeoffs, not any real-world security property.
"""

import itertools
import random
import unittest

from quorum.shamir import PRIME, combine, split
from quorum.sim import POLICIES, SCENARIOS, run_benchmark, run_simulation
from quorum.workflow import Proposal, QuorumGroup


class ShamirTests(unittest.TestCase):
    def test_roundtrip_any_k_subset(self):
        secret = 12345678901234567890
        shares = split(secret, 3, 5, random.Random(7))
        self.assertEqual(len(shares), 5)
        self.assertEqual([x for x, _y in shares], [1, 2, 3, 4, 5])
        for subset in itertools.combinations(shares, 3):
            self.assertEqual(combine(subset), secret)
        # More than k consistent shares still reconstruct.
        self.assertEqual(combine(shares), secret)
        self.assertEqual(combine(shares[:4]), secret)

    def test_roundtrip_thresholds_and_edge_secrets(self):
        for secret, k, n in [(0, 1, 1), (1, 1, 4), (PRIME - 1, 2, 3),
                             (42, 4, 7), (987654321, 5, 5)]:
            shares = split(secret, k, n, random.Random(99))
            self.assertEqual(combine(shares[:k]), secret)
            self.assertEqual(combine(shares[-k:]), secret)

    def test_k_minus_one_shares_do_not_reconstruct(self):
        secret = 555444333222111
        shares = split(secret, 3, 5, random.Random(1234))
        for subset in itertools.combinations(shares, 2):
            self.assertNotEqual(combine(subset), secret)
        shares = split(secret, 4, 7, random.Random(4321))
        for subset in itertools.combinations(shares, 3):
            self.assertNotEqual(combine(subset), secret)

    def test_seeded_split_is_reproducible(self):
        self.assertEqual(
            split(42, 2, 3, random.Random(5)),
            split(42, 2, 3, random.Random(5)),
        )

    def test_split_validation(self):
        rng = random.Random(1)
        for secret, k, n in [(-1, 2, 3), (PRIME, 2, 3), (42, 0, 3),
                             (42, 4, 3), (42, 2, 0)]:
            with self.assertRaises(ValueError):
                split(secret, k, n, rng)

    def test_combine_validation(self):
        shares = split(42, 2, 3, random.Random(1))
        with self.assertRaises(ValueError):
            combine([])
        with self.assertRaises(ValueError):  # duplicate x
            combine([shares[0], shares[0]])
        with self.assertRaises(ValueError):  # x = 0 is the secret itself
            combine([(0, 42), shares[1]])
        with self.assertRaises(ValueError):  # y outside the field
            combine([(1, PRIME), shares[1]])


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.group = QuorumGroup(["ana", "bo", "cy", "di", "ed"], k=3)
        self.group.propose(Proposal("p1", "send the message"))

    def test_pending_until_k_distinct_approvals(self):
        self.assertEqual(self.group.status("p1"), "pending")
        self.assertFalse(self.group.can_execute("p1"))
        self.assertEqual(self.group.approve("ana", "p1"), "pending")
        self.assertEqual(self.group.approve("bo", "p1"), "pending")
        self.assertFalse(self.group.can_execute("p1"))
        self.assertEqual(self.group.approve("cy", "p1"), "approved")
        self.assertEqual(self.group.status("p1"), "approved")
        self.assertTrue(self.group.can_execute("p1"))

    def test_single_member_can_never_execute_when_k_above_one(self):
        self.group.approve("ana", "p1")
        with self.assertRaises(ValueError):  # duplicate approval
            self.group.approve("ana", "p1")
        self.assertFalse(self.group.can_execute("p1"))
        self.assertEqual(self.group.approval_count("p1"), 1)

    def test_non_member_rejected(self):
        with self.assertRaises(ValueError):
            self.group.approve("mallory", "p1")
        self.assertEqual(self.group.approval_count("p1"), 0)

    def test_expiry_by_ticks(self):
        group = QuorumGroup(["ana", "bo", "cy"], k=2, expiry_ticks=5)
        group.propose("p1", "act")
        group.approve("ana", "p1")
        group.advance(4)
        self.assertEqual(group.status("p1"), "pending")
        group.advance(1)
        self.assertEqual(group.status("p1"), "expired")
        self.assertFalse(group.can_execute("p1"))
        with self.assertRaises(ValueError):
            group.approve("bo", "p1")

    def test_approved_proposal_survives_expiry_window(self):
        group = QuorumGroup(["ana", "bo", "cy"], k=2, expiry_ticks=5)
        group.propose("p1", "act")
        group.approve("ana", "p1")
        group.approve("bo", "p1")
        group.advance(100)
        self.assertEqual(group.status("p1"), "approved")
        self.assertTrue(group.can_execute("p1"))

    def test_per_proposal_expiry_window(self):
        group = QuorumGroup(["ana", "bo"], k=2, expiry_ticks=50)
        group.propose(Proposal("short", "act", expiry_ticks=2))
        group.advance(2)
        self.assertEqual(group.status("short"), "expired")

    def test_single_policy_executes_with_one_approval(self):
        group = QuorumGroup(["ana"], k=1)
        group.propose("p1", "act")
        self.assertFalse(group.can_execute("p1"))
        group.approve("ana", "p1")
        self.assertTrue(group.can_execute("p1"))

    def test_group_and_proposal_validation(self):
        with self.assertRaises(ValueError):
            QuorumGroup([], k=1)
        with self.assertRaises(ValueError):
            QuorumGroup(["ana", "ana"], k=1)
        with self.assertRaises(ValueError):
            QuorumGroup(["ana", "bo"], k=3)
        with self.assertRaises(ValueError):
            QuorumGroup(["ana", "bo"], k=0)
        with self.assertRaises(ValueError):  # duplicate proposal id
            self.group.propose(Proposal("p1", "again"))
        with self.assertRaises(ValueError):  # unknown proposal
            self.group.status("nope")
        with self.assertRaises(ValueError):
            self.group.advance(-1)


class SimulationTests(unittest.TestCase):
    def test_metrics_shape_and_ranges(self):
        metrics = run_simulation("quorum-3-of-5", "normal", seed=42)
        self.assertEqual(
            set(metrics),
            {"availability", "compromise_rate", "mean_latency_ticks",
             "approvals_mean", "blocked_rate"},
        )
        for value in metrics.values():
            self.assertIsInstance(value, float)
        self.assertTrue(0.0 <= metrics["availability"] <= 1.0)
        self.assertTrue(0.0 <= metrics["compromise_rate"] <= 1.0)
        self.assertAlmostEqual(
            metrics["blocked_rate"], 1.0 - metrics["availability"]
        )

    def test_deterministic_per_seed(self):
        first = run_simulation("quorum-4-of-7", "members_offline", seed=42)
        second = run_simulation("quorum-4-of-7", "members_offline", seed=42)
        self.assertEqual(first, second)
        other = run_simulation("quorum-4-of-7", "members_offline", seed=43)
        self.assertNotEqual(first, other)

    def test_invalid_policy_and_scenario_rejected(self):
        with self.assertRaises(ValueError):
            run_simulation("quorum-9-of-9", "normal")
        with self.assertRaises(ValueError):
            run_simulation("single", "meteor_strike")

    def test_compromise_thresholds_under_theft_and_coercion(self):
        bench = run_benchmark()
        theft = bench["device_theft"]
        # Any copied share compromises single; theft caps at 2 shares.
        self.assertEqual(theft["single"]["compromise_rate"], 1.0)
        self.assertGreater(theft["quorum-2-of-3"]["compromise_rate"], 0.0)
        self.assertLess(theft["quorum-2-of-3"]["compromise_rate"], 0.5)
        self.assertEqual(theft["quorum-3-of-5"]["compromise_rate"], 0.0)
        self.assertEqual(theft["quorum-4-of-7"]["compromise_rate"], 0.0)
        coercion = bench["coercion"]
        # Coercion reaches up to 3 members: strictly worse than theft for
        # mid quorums, still short of 4-of-7.
        self.assertEqual(coercion["single"]["compromise_rate"], 1.0)
        self.assertGreater(
            coercion["quorum-2-of-3"]["compromise_rate"],
            theft["quorum-2-of-3"]["compromise_rate"],
        )
        self.assertGreater(coercion["quorum-3-of-5"]["compromise_rate"], 0.0)
        self.assertEqual(coercion["quorum-4-of-7"]["compromise_rate"], 0.0)
        # No attacker in these scenarios.
        for scenario in ("normal", "lost_shares", "members_offline"):
            for policy in POLICIES:
                self.assertEqual(bench[scenario][policy]["compromise_rate"], 0.0)

    def test_collusion_compromise_falls_with_quorum_size(self):
        collusion = run_benchmark()["collusion"]
        rates = [collusion[policy]["compromise_rate"] for policy in POLICIES]
        self.assertEqual(rates, sorted(rates, reverse=True))
        # But collusion at/above k always wins sometimes: never zero.
        self.assertTrue(all(rate > 0.0 for rate in rates))

    def test_latency_rises_and_availability_falls_with_k_in_normal(self):
        normal = run_benchmark()["normal"]
        latencies = [normal[policy]["mean_latency_ticks"] for policy in POLICIES]
        self.assertEqual(latencies, sorted(latencies))
        availabilities = [normal[policy]["availability"] for policy in POLICIES]
        self.assertEqual(availabilities, sorted(availabilities, reverse=True))
        self.assertGreater(normal["single"]["availability"], 0.99)

    def test_availability_cliff_when_shares_lost_or_members_offline(self):
        bench = run_benchmark()
        for scenario in ("lost_shares", "members_offline"):
            # Every policy is less available than in the normal scenario...
            for policy in POLICIES:
                self.assertLess(
                    bench[scenario][policy]["availability"],
                    bench["normal"][policy]["availability"],
                )
            # ...and 4-of-7 falls off the cliff: gathering four approvals
            # from a shrunken, slower pool inside the expiry window.
            self.assertLess(
                bench[scenario]["quorum-4-of-7"]["availability"],
                bench[scenario]["single"]["availability"],
            )
            self.assertLess(
                bench[scenario]["quorum-4-of-7"]["availability"], 0.75
            )

    def test_approvals_mean_tracks_threshold(self):
        normal = run_benchmark()["normal"]
        self.assertAlmostEqual(normal["single"]["approvals_mean"], 1.0, places=2)
        self.assertGreater(
            normal["quorum-4-of-7"]["approvals_mean"],
            normal["quorum-2-of-3"]["approvals_mean"],
        )
        self.assertLessEqual(normal["quorum-4-of-7"]["approvals_mean"], 4.0)

    def test_benchmark_shape_and_determinism(self):
        bench = run_benchmark()
        self.assertEqual(list(bench), list(SCENARIOS))
        for scenario in SCENARIOS:
            self.assertEqual(list(bench[scenario]), list(POLICIES))
        self.assertEqual(bench, run_benchmark())
        # A single-seed benchmark equals that seed's simulation.
        one = run_benchmark(seeds=(42,))
        self.assertEqual(
            one["coercion"]["quorum-3-of-5"],
            run_simulation("quorum-3-of-5", "coercion", seed=42),
        )
        with self.assertRaises(ValueError):
            run_benchmark(seeds=())


if __name__ == "__main__":
    unittest.main()
