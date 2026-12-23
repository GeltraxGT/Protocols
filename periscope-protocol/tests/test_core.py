import json
import unittest

from periscope import POLICIES, SCENARIOS, generate_world, run_simulation


def mean(policy, scenario, key, seeds=range(1, 6)):
    return sum(run_simulation(policy, scenario, seed=s)[key]
               for s in seeds) / len(list(seeds))


class TestApi(unittest.TestCase):
    def test_all_policy_scenario_combinations(self):
        for policy in POLICIES:
            for scenario in SCENARIOS:
                r = run_simulation(policy, scenario, seed=7, ticks=300)
                self.assertEqual(r["policy"], policy)
                self.assertEqual(r["scenario"], scenario)
                for key in ("coverage", "mean_detection_latency_ticks",
                            "exposure_ticks", "spotted_count",
                            "mean_staleness_ticks", "freshness",
                            "sweep_count"):
                    self.assertIn(key, r)

    def test_result_is_json_serialisable(self):
        for policy in POLICIES:
            r = run_simulation(policy, "glint", seed=3, ticks=300)
            self.assertEqual(json.loads(json.dumps(r)), r)

    def test_unknown_policy_and_scenario_rejected(self):
        with self.assertRaises(ValueError):
            run_simulation("telescope", "open")
        with self.assertRaises(ValueError):
            run_simulation("periscope", "foggy")
        with self.assertRaises(ValueError):
            run_simulation("periscope", "open", ticks=0)

    def test_deterministic_per_seed(self):
        a = run_simulation("periscope", "watchful", seed=42)
        b = run_simulation("periscope", "watchful", seed=42)
        self.assertEqual(a, b)
        c = run_simulation("periscope", "watchful", seed=43)
        self.assertNotEqual(a["target_events"], c["target_events"])


class TestIdenticalDemand(unittest.TestCase):
    def test_same_demand_across_policies(self):
        for scenario in SCENARIOS:
            results = [run_simulation(p, scenario, seed=11)
                       for p in POLICIES]
            for key in ("targets_total", "target_events",
                        "obstructed_sectors", "watchers"):
                self.assertEqual(len({json.dumps(r[key]) for r in results}),
                                 1, f"{scenario}/{key} differs by policy")

    def test_world_generation_is_policy_independent(self):
        w1 = generate_world("busy", seed=5, ticks=200)
        w2 = generate_world("busy", seed=5, ticks=200)
        self.assertEqual(w1["targets_at"], w2["targets_at"])
        self.assertEqual(w1["watcher_scans"], w2["watcher_scans"])
        self.assertEqual(w1["spot_rolls"], w2["spot_rolls"])


class TestMetricSanity(unittest.TestCase):
    def test_bounds(self):
        for policy in POLICIES:
            for scenario in SCENARIOS:
                r = run_simulation(policy, scenario, seed=2, ticks=400)
                self.assertTrue(0.0 <= r["coverage"] <= 1.0)
                self.assertTrue(0.0 <= r["detection_rate"] <= 1.0)
                self.assertTrue(0 <= r["exposure_ticks"] <= r["ticks"])
                self.assertGreaterEqual(r["spotted_count"], 0)
                self.assertTrue(0.0 <= r["mean_staleness_ticks"]
                                <= r["staleness_cap_ticks"])
                self.assertEqual(r["targets_detected"]
                                 + r["targets_undetected"],
                                 r["targets_total"])
                if r["mean_detection_latency_ticks"] is not None:
                    self.assertGreaterEqual(
                        r["mean_detection_latency_ticks"], 0)

    def test_sweep_counts(self):
        self.assertGreater(
            run_simulation("periscope", "open", seed=1)["sweep_count"], 0)
        self.assertGreater(
            run_simulation("periscope_peek", "open", seed=1)["sweep_count"],
            0)
        self.assertEqual(
            run_simulation("direct", "open", seed=1)["sweep_count"], 0)
        self.assertEqual(
            run_simulation("fixed_mirror", "open", seed=1)["sweep_count"], 0)

    def test_exposure_ordering(self):
        # Peek is up least; always-up policies most (minus spot cooldowns).
        peek = mean("periscope_peek", "open", "exposure_ticks")
        peri = mean("periscope", "open", "exposure_ticks")
        fixed = mean("fixed_mirror", "open", "exposure_ticks")
        self.assertLess(peek, peri)
        self.assertLess(peri, fixed)


class TestHonestTradeoffs(unittest.TestCase):
    """Aggregate (seeds 1..5) directional claims -- losses included."""

    def test_direct_wins_open_but_gets_spotted(self):
        self.assertGreater(mean("direct", "open", "coverage"),
                           mean("periscope", "open", "coverage") * 3)
        self.assertLess(mean("direct", "open",
                             "mean_detection_latency_ticks"),
                        mean("periscope", "open",
                             "mean_detection_latency_ticks"))
        self.assertGreater(mean("direct", "open", "spotted_count"),
                           mean("periscope", "open", "spotted_count") * 3)

    def test_periscope_wins_detection_when_obstructed(self):
        self.assertGreater(mean("periscope", "obstructed", "detection_rate"),
                           mean("direct", "obstructed", "detection_rate")
                           + 0.3)
        self.assertLess(mean("periscope", "obstructed",
                             "mean_staleness_ticks"),
                        mean("direct", "obstructed",
                             "mean_staleness_ticks") / 2)

    def test_peek_is_stealthiest_and_sees_least(self):
        for scenario in ("watchful", "glint"):
            self.assertLess(mean("periscope_peek", scenario, "spotted_count"),
                            mean("periscope", scenario, "spotted_count"))
            self.assertLess(mean("periscope_peek", scenario, "coverage"),
                            mean("periscope", scenario, "coverage") / 2)
            self.assertLess(mean("periscope_peek", scenario,
                                 "detection_rate"),
                            mean("periscope", scenario, "detection_rate"))

    def test_fixed_mirror_coverage_without_detection(self):
        # Always staring at two sectors buys target-tick coverage but most
        # targets are never seen and the rest of the ring goes stale.
        self.assertGreater(mean("fixed_mirror", "open", "coverage"),
                           mean("periscope", "open", "coverage"))
        self.assertLess(mean("fixed_mirror", "open", "detection_rate"),
                        mean("periscope", "open", "detection_rate") / 2)
        self.assertGreater(mean("fixed_mirror", "open",
                                "mean_staleness_ticks"), 80)

    def test_glint_and_watchers_hurt_exposed_policies(self):
        self.assertGreater(mean("direct", "glint", "spotted_count"),
                           mean("direct", "open", "spotted_count"))
        self.assertGreater(mean("periscope", "watchful", "spotted_count"),
                           mean("periscope", "open", "spotted_count"))
        self.assertLess(mean("direct", "glint", "coverage"),
                        mean("direct", "open", "coverage") / 2)


if __name__ == "__main__":
    unittest.main()
