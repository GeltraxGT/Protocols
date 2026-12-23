import unittest

from bonsai import POLICIES, SCENARIOS, generate_trace, run_simulation

RESULT_KEYS = {
    "policy", "scenario", "seed", "ticks", "final_size", "peak_size",
    "mean_size", "final_health", "min_health", "delivered_value",
    "rejected_value", "pruned_value", "pruned_count", "maintenance_cost",
    "pruning_cost", "repot_count", "rewrite_count", "incidents",
    "total_cost", "cost_per_value", "value_per_size", "final_branches",
    "history",
}
HISTORY_KEYS = {
    "tick", "season", "size", "branches", "health", "value", "cost",
    "pruned", "root_bound",
}


class ContractShapeTest(unittest.TestCase):
    def test_policies_and_scenarios(self):
        self.assertEqual(POLICIES, ("bonsai", "unpruned", "rewrite"))
        for name in ("steady_pressure", "feature_flood", "shifting_taste",
                     "maintenance_drought", "legacy_debt"):
            self.assertIn(name, SCENARIOS)
            cfg = SCENARIOS[name]
            for key in ("ticks", "arrival_rate", "value_mean", "size_mean",
                        "obsolescence", "maintenance_budget", "initial_size",
                        "initial_branches"):
                self.assertIn(key, cfg)

    def test_result_and_history_keys(self):
        result = run_simulation("bonsai", "steady_pressure", seed=42)
        self.assertEqual(set(result), RESULT_KEYS)
        self.assertEqual(len(result["history"]), result["ticks"])
        for entry in result["history"]:
            self.assertEqual(set(entry), HISTORY_KEYS)
            self.assertIn(entry["season"], ("growth", "rest"))
        self.assertEqual([h["tick"] for h in result["history"]],
                         list(range(result["ticks"])))

    def test_unknown_names_raise(self):
        with self.assertRaises(ValueError):
            run_simulation("chainsaw", "steady_pressure")
        with self.assertRaises(ValueError):
            run_simulation("bonsai", "hurricane")
        with self.assertRaises(ValueError):
            generate_trace("hurricane")


class DeterminismAndFairnessTest(unittest.TestCase):
    def test_determinism(self):
        for policy in POLICIES:
            first = run_simulation(policy, "feature_flood", seed=7)
            second = run_simulation(policy, "feature_flood", seed=7)
            self.assertEqual(first, second)

    def test_seed_changes_trace(self):
        self.assertNotEqual(generate_trace("feature_flood", 1)["arrivals"],
                            generate_trace("feature_flood", 2)["arrivals"])

    def test_identical_trace_across_policies(self):
        # The trace depends only on (scenario, seed): generating it
        # before/after any policy run yields the identical requests,
        # and unpruned (accepts all, never prunes) accounts for every
        # unit of offered value -- so bonsai's delivered+rejected can
        # never exceed what unpruned was offered on the same trace.
        trace_before = generate_trace("feature_flood", 42)
        offered = sum(value for tick in trace_before["arrivals"]
                      for _size, value in tick)
        bonsai = run_simulation("bonsai", "feature_flood", seed=42)
        unpruned = run_simulation("unpruned", "feature_flood", seed=42)
        trace_after = generate_trace("feature_flood", 42)
        self.assertEqual(trace_before["arrivals"], trace_after["arrivals"])
        self.assertEqual(trace_before["incident_us"],
                         trace_after["incident_us"])
        self.assertEqual(unpruned["rejected_value"], 0.0)
        self.assertEqual(unpruned["pruned_count"], 0)
        # Unpruned delivered = initial embodied value + all offered.
        initial = unpruned["delivered_value"] - offered
        self.assertGreater(initial, 0.0)
        self.assertLessEqual(
            bonsai["delivered_value"] + bonsai["rejected_value"],
            unpruned["delivered_value"] + 1e-6)


class MechanicsTest(unittest.TestCase):
    def test_bonsai_smaller_than_unpruned_under_flood(self):
        bonsai = run_simulation("bonsai", "feature_flood", seed=42)
        unpruned = run_simulation("unpruned", "feature_flood", seed=42)
        self.assertLess(bonsai["final_size"], unpruned["final_size"])
        self.assertLess(bonsai["mean_size"], unpruned["mean_size"])
        self.assertGreater(bonsai["pruned_count"], 0)
        self.assertGreater(bonsai["pruned_value"], 0.0)
        self.assertGreater(bonsai["rejected_value"], 0.0)
        self.assertGreater(bonsai["pruning_cost"], 0.0)
        self.assertGreater(bonsai["final_health"], unpruned["final_health"])

    def test_repotting_occurs_under_root_binding(self):
        counts = [run_simulation("bonsai", "feature_flood", seed=s)["repot_count"]
                  for s in (1, 2, 3, 42)]
        self.assertTrue(any(c > 0 for c in counts), counts)
        # Root bound resets after a repot: some history drop is large.
        result = run_simulation("bonsai", "feature_flood", seed=42)
        bounds = [h["root_bound"] for h in result["history"]]
        self.assertTrue(any(a - b > 0.3 for a, b in zip(bounds, bounds[1:])))

    def test_rewrite_resets_size(self):
        result = run_simulation("rewrite", "feature_flood", seed=42)
        self.assertGreater(result["rewrite_count"], 0)
        sizes = [h["size"] for h in result["history"]]
        drops = [a - b for a, b in zip(sizes, sizes[1:])]
        self.assertGreater(max(drops), 100.0)  # a hard cut, not drift
        self.assertLess(result["final_size"],
                        run_simulation("unpruned", "feature_flood",
                                       seed=42)["final_size"])

    def test_seasons_alternate(self):
        result = run_simulation("bonsai", "steady_pressure", seed=42)
        seasons = [h["season"] for h in result["history"]]
        self.assertIn("growth", seasons)
        self.assertIn("rest", seasons)
        self.assertEqual(seasons[:12],
                         ["growth"] * 8 + ["rest"] * 4)

    def test_honest_losses_exist(self):
        # Bonsai pays overhead and turns value away; it must not win
        # delivered value against accept-everything on the same trace.
        for scenario in SCENARIOS:
            bonsai = run_simulation("bonsai", scenario, seed=42)
            unpruned = run_simulation("unpruned", scenario, seed=42)
            self.assertLess(bonsai["delivered_value"],
                            unpruned["delivered_value"], scenario)
            self.assertGreater(bonsai["pruning_cost"], 0.0, scenario)


class BoundsTest(unittest.TestCase):
    def test_bounds_all_policies_scenarios(self):
        for scenario in SCENARIOS:
            for policy in POLICIES:
                result = run_simulation(policy, scenario, seed=3)
                self.assertGreaterEqual(result["final_size"], 0.0)
                self.assertGreaterEqual(result["peak_size"],
                                        result["final_size"] - 1e-9)
                for health in (result["final_health"], result["min_health"]):
                    self.assertGreaterEqual(health, 0.0)
                    self.assertLessEqual(health, 1.0)
                self.assertGreaterEqual(result["total_cost"],
                                        result["maintenance_cost"])
                for entry in result["history"]:
                    self.assertGreaterEqual(entry["size"], 0.0)
                    self.assertGreaterEqual(entry["branches"], 0)
                    self.assertGreaterEqual(entry["health"], 0.0)
                    self.assertLessEqual(entry["health"], 1.0)
                    self.assertGreaterEqual(entry["root_bound"], 0.0)
                    self.assertLessEqual(entry["root_bound"], 1.0)
                    self.assertGreaterEqual(entry["cost"], 0.0)
                    self.assertGreaterEqual(entry["pruned"], 0.0)


if __name__ == "__main__":
    unittest.main()
