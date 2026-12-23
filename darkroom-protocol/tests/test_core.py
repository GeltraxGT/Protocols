"""RESEARCH TOY — simulation only. Tests for the Darkroom core slice."""

import json
import unittest

from darkroom import (
    POLICIES,
    ROTATION_SCHEDULES,
    SCENARIOS,
    DropStore,
    demand_hash,
    derive_drop,
    generate_demand,
    mint_postage,
    run_simulation,
    verify_postage,
)


class TestDropDerivation(unittest.TestCase):
    def test_deterministic_per_secret_and_epoch(self):
        self.assertEqual(derive_drop(b"s3cret", 4), derive_drop(b"s3cret", 4))

    def test_rotates_with_epoch(self):
        ids = {derive_drop(b"s3cret", e) for e in range(20)}
        self.assertEqual(len(ids), 20)

    def test_differs_by_secret(self):
        self.assertNotEqual(derive_drop(b"alice-bob", 1),
                            derive_drop(b"alice-carol", 1))

    def test_rejects_bad_inputs(self):
        with self.assertRaises(ValueError):
            derive_drop(b"", 1)
        with self.assertRaises(ValueError):
            derive_drop(b"x", -1)


class TestPostage(unittest.TestCase):
    def test_mint_and_verify(self):
        nonce = mint_postage("drop-a", b"hello", difficulty=8)
        self.assertTrue(verify_postage("drop-a", b"hello", nonce, 8))

    def test_postage_bound_to_drop_and_payload(self):
        nonce = mint_postage("drop-a", b"hello", difficulty=10)
        # Replay onto another drop/payload must not verify at the same
        # difficulty (deterministic for this fixed case).
        self.assertFalse(verify_postage("drop-b", b"hello", nonce, 10))
        self.assertFalse(verify_postage("drop-a", b"tampered", nonce, 10))

    def test_negative_nonce_rejected(self):
        self.assertFalse(verify_postage("drop-a", b"hello", -1, 0))


class TestDropStore(unittest.TestCase):
    def _leave(self, store, drop="d1", payload=b"msg", tick=0, epoch=0):
        nonce = mint_postage(drop, payload, store.postage_difficulty)
        return store.leave(drop, payload, tick, epoch, nonce)

    def test_async_leave_pickup(self):
        store = DropStore()
        self.assertTrue(self._leave(store))
        self.assertEqual(store.pickup("d1", tick=5), [b"msg"])
        # Pickup removes: a second pickup finds nothing.
        self.assertEqual(store.pickup("d1", tick=6), [])

    def test_expiry(self):
        store = DropStore(ttl_ticks=10)
        self.assertTrue(self._leave(store, tick=0))
        self.assertEqual(store.pickup("d1", tick=11), [])
        self.assertEqual(store.expired, 1)

    def test_postage_required(self):
        store = DropStore()
        self.assertFalse(store.leave("d1", b"spam", 0, 0, postage_nonce=None))
        wrong = mint_postage("other-drop", b"spam", 8)
        self.assertFalse(verify_postage("d1", b"spam", wrong, 8))
        self.assertFalse(store.leave("d1", b"spam", 0, 0, postage_nonce=wrong))
        self.assertEqual(store.rejected_postage, 2)

    def test_no_postage_store_accepts(self):
        store = DropStore(require_postage=False)
        self.assertTrue(store.leave("d1", b"msg", 0, 0))
        self.assertEqual(store.pickup("d1", 1), [b"msg"])

    def test_rate_cap_per_drop_epoch(self):
        store = DropStore(require_postage=False, rate_cap_per_epoch=3)
        results = [store.leave("d1", b"m", 0, 0) for _ in range(5)]
        self.assertEqual(results, [True, True, True, False, False])
        self.assertEqual(store.rejected_rate_cap, 2)
        # A new epoch (rotated drop) has a fresh allowance.
        self.assertTrue(store.leave("d2", b"m", 10, 1))

    def test_wrong_drop_pickup_empty(self):
        store = DropStore(require_postage=False)
        store.leave("d1", b"msg", 0, 0)
        self.assertEqual(store.pickup("other", 1), [])


class TestDemand(unittest.TestCase):
    def test_identical_demand_across_policies(self):
        hashes = {run_simulation(p, "calm", seed=7)["demand_hash"]
                  for p in POLICIES}
        self.assertEqual(len(hashes), 1)

    def test_demand_depends_only_on_seed(self):
        self.assertEqual(generate_demand(3), generate_demand(3))
        self.assertNotEqual(demand_hash(generate_demand(3)),
                            demand_hash(generate_demand(4)))


class TestRunSimulation(unittest.TestCase):
    def test_all_combinations_json_serialisable_and_bounded(self):
        for policy in POLICIES:
            for scenario in SCENARIOS:
                with self.subTest(policy=policy, scenario=scenario):
                    r = run_simulation(policy, scenario, seed=7)
                    json.dumps(r)  # must not raise
                    self.assertEqual(r["policy"], policy)
                    self.assertEqual(r["scenario"], scenario)
                    self.assertGreater(r["messages_attempted"], 0)
                    self.assertLessEqual(r["messages_delivered"],
                                         r["messages_attempted"])
                    self.assertTrue(0.0 <= r["rendezvous_success"] <= 1.0)
                    self.assertTrue(0.0 <= r["observer_link_accuracy"] <= 1.0)
                    self.assertGreaterEqual(r["mean_latency_ticks"], 0)
                    self.assertGreater(r["drops_visited"], 0)
                    self.assertLessEqual(r["spam_delivered"],
                                         r["spam_attempted"])

    def test_deterministic_for_seed(self):
        self.assertEqual(run_simulation("darkroom", "predictor", seed=11),
                         run_simulation("darkroom", "predictor", seed=11))

    def test_unknown_policy_and_scenario_raise(self):
        with self.assertRaises(ValueError):
            run_simulation("smoke_signals", "calm")
        with self.assertRaises(ValueError):
            run_simulation("darkroom", "apocalypse")

    def test_rotation_schedules_ordered(self):
        self.assertLess(ROTATION_SCHEDULES["fast"],
                        ROTATION_SCHEDULES["medium"])
        self.assertLess(ROTATION_SCHEDULES["medium"],
                        ROTATION_SCHEDULES["slow"])
        fast = run_simulation("darkroom", "fast_rotation", seed=7)
        calm = run_simulation("darkroom", "calm", seed=7)
        self.assertEqual(fast["rotation_schedule"], "fast")
        self.assertLess(fast["rotation_period_ticks"],
                        calm["rotation_period_ticks"])

    def test_directory_wins_latency_and_success_loses_privacy(self):
        # The honest headline: central directory is better at delivery,
        # catastrophically worse for linkability.
        dark = run_simulation("darkroom", "calm", seed=7)
        dire = run_simulation("directory", "calm", seed=7)
        self.assertLess(dire["mean_latency_ticks"], dark["mean_latency_ticks"])
        self.assertGreaterEqual(dire["rendezvous_success"],
                                dark["rendezvous_success"])
        self.assertGreater(dire["observer_link_accuracy"], 0.9)
        self.assertLess(dark["observer_link_accuracy"], 0.25)
        self.assertLess(dire["drops_visited"], dark["drops_visited"])

    def test_postage_caps_sybil_flood(self):
        dark = run_simulation("darkroom", "sybil_flood", seed=7)
        bare = run_simulation("darkroom_no_postage", "sybil_flood", seed=7)
        self.assertEqual(dark["spam_attempted"], bare["spam_attempted"])
        self.assertLess(dark["spam_delivered"], bare["spam_delivered"] / 10)
        # Without postage the flood evicts legitimate rendezvous.
        self.assertLess(bare["rendezvous_success"],
                        dark["rendezvous_success"] - 0.2)
        self.assertGreater(bare["evicted_by_spam"], dark["evicted_by_spam"])

    def test_postage_costs_latency_when_calm(self):
        dark = run_simulation("darkroom", "calm", seed=7)
        bare = run_simulation("darkroom_no_postage", "calm", seed=7)
        self.assertGreater(dark["mean_latency_ticks"],
                           bare["mean_latency_ticks"])

    def test_fast_rotation_costs_drops_and_success(self):
        calm = run_simulation("darkroom", "calm", seed=7)
        fast = run_simulation("darkroom", "fast_rotation", seed=7)
        self.assertGreater(fast["drops_visited_per_message"],
                           calm["drops_visited_per_message"] * 1.5)
        self.assertLess(fast["rendezvous_success"],
                        calm["rendezvous_success"])
        self.assertLess(fast["mean_latency_ticks"],
                        calm["mean_latency_ticks"])

    def test_clock_skew_hurts_darkroom_not_directory(self):
        calm = run_simulation("darkroom", "calm", seed=7)
        skew = run_simulation("darkroom", "clock_skew", seed=7)
        self.assertLess(skew["rendezvous_success"],
                        calm["rendezvous_success"])
        self.assertGreater(skew["drops_visited_per_message"],
                           calm["drops_visited_per_message"])
        dire = run_simulation("directory", "clock_skew", seed=7)
        self.assertGreater(dire["rendezvous_success"], 0.9)

    def test_observer_watch_raises_link_accuracy(self):
        calm = run_simulation("darkroom", "calm", seed=7)
        watch = run_simulation("darkroom", "observer_watch", seed=7)
        self.assertGreater(watch["observer_link_accuracy"],
                           calm["observer_link_accuracy"])
        # Even watched hard, rotating drops stay far below the directory.
        dire = run_simulation("directory", "observer_watch", seed=7)
        self.assertLess(watch["observer_link_accuracy"],
                        dire["observer_link_accuracy"] - 0.5)

    def test_predictor_leak_breaks_unlinkability(self):
        calm = run_simulation("darkroom", "calm", seed=7)
        pred = run_simulation("darkroom", "predictor", seed=7)
        self.assertGreater(pred["observer_link_accuracy"],
                           calm["observer_link_accuracy"] + 0.2)
        # Targeted spam at predicted drops also costs rendezvous.
        self.assertLessEqual(pred["rendezvous_success"],
                             calm["rendezvous_success"])

    def test_aggregate_orderings_hold_across_seeds(self):
        # Guard against seed-7 luck: average a handful of seeds.
        def avg(policy, scenario, key):
            return sum(run_simulation(policy, scenario, seed=s)[key]
                       for s in range(5)) / 5

        self.assertGreater(avg("directory", "calm", "observer_link_accuracy"),
                           avg("darkroom", "calm", "observer_link_accuracy") + 0.5)
        self.assertLess(
            avg("darkroom_no_postage", "sybil_flood", "rendezvous_success"),
            avg("darkroom", "sybil_flood", "rendezvous_success") - 0.2)
        self.assertGreater(avg("darkroom", "predictor",
                               "observer_link_accuracy"),
                           avg("darkroom", "calm", "observer_link_accuracy"))


if __name__ == "__main__":
    unittest.main()
