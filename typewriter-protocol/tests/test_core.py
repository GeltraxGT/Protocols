"""Tests for the typewriter core simulation (Slice A).

Layout comparisons assert invariants only (identical trace, sane metrics),
never a predetermined winner: which layout jams least under the
slot-adjacency model is a measured result for the bench/README, not an
assumption baked into the tests.
"""

import json
import unittest

from typewriter import POLICIES, SCENARIOS, run_simulation

CONTRACT_METRICS = {
    "policy",
    "scenario",
    "seed",
    "chars_attempted",
    "chars_completed",
    "jams",
    "jam_rate_per_1000",
    "nominal_wpm",
    "effective_wpm",
    "total_time_s",
    "carriage_returns",
    "ribbon_reversals",
    "ribbon_replacements",
    "faded_chars",
    "ink_remaining",
}


class ContractSurfaceTest(unittest.TestCase):
    def test_policies_and_scenarios(self):
        self.assertEqual(
            set(POLICIES), {"qwerty", "dvorak", "colemak", "alphabetical"}
        )
        self.assertEqual(
            set(SCENARIOS),
            {"slow", "office", "fast", "burst", "long_document", "worn_ribbon"},
        )

    def test_metrics_keys_and_json_serialisable(self):
        for policy in POLICIES:
            for scenario in SCENARIOS:
                result = run_simulation(policy, scenario)
                self.assertTrue(
                    CONTRACT_METRICS.issubset(result),
                    f"{policy}/{scenario} missing "
                    f"{CONTRACT_METRICS - set(result)}",
                )
                self.assertEqual(result["policy"], policy)
                self.assertEqual(result["scenario"], scenario)
                self.assertEqual(result["seed"], 42)
                json.dumps(result)  # must not raise

    def test_unknown_policy_or_scenario_raises(self):
        with self.assertRaises(ValueError):
            run_simulation("azerty", "office")
        with self.assertRaises(ValueError):
            run_simulation("qwerty", "turbo")


class DeterminismAndTraceTest(unittest.TestCase):
    def test_deterministic_same_inputs(self):
        for policy in POLICIES:
            first = run_simulation(policy, "burst", seed=7)
            second = run_simulation(policy, "burst", seed=7)
            self.assertEqual(first, second)

    def test_different_seed_changes_trace(self):
        a = run_simulation("qwerty", "office", seed=1)
        b = run_simulation("qwerty", "office", seed=2)
        self.assertNotEqual(
            (a["chars_attempted"], a["jams"], a["total_time_s"]),
            (b["chars_attempted"], b["jams"], b["total_time_s"]),
        )

    def test_identical_trace_across_layouts(self):
        # Same scenario+seed: text length, carriage returns, ribbon wear
        # and fading are layout-independent; only jams (and hence time)
        # may differ.
        results = [run_simulation(p, "long_document", seed=42) for p in POLICIES]
        for key in (
            "chars_attempted",
            "chars_completed",
            "carriage_returns",
            "ribbon_reversals",
            "ribbon_replacements",
            "faded_chars",
            "ink_remaining",
            "letter_digraphs",
            "shifts",
        ):
            values = {r[key] for r in results}
            self.assertEqual(len(values), 1, f"{key} differs across layouts: {values}")


class MechanicsTest(unittest.TestCase):
    def test_jam_rate_rises_with_speed(self):
        # Aggregate over seeds so the claim is about the model, not one trace.
        totals = {}
        for scenario in ("slow", "office", "fast"):
            totals[scenario] = sum(
                run_simulation("qwerty", scenario, seed=s)["jam_rate_per_1000"]
                for s in range(8)
            )
        self.assertLess(totals["slow"], totals["office"])
        self.assertLess(totals["office"], totals["fast"])

    def test_burst_jams_more_than_steady_office(self):
        burst = sum(
            run_simulation("qwerty", "burst", seed=s)["jams"] for s in range(8)
        )
        office = sum(
            run_simulation("qwerty", "office", seed=s)["jams"] for s in range(8)
        )
        self.assertGreater(burst, office)

    def test_worn_ribbon_more_faded_and_replaced(self):
        worn = run_simulation("qwerty", "worn_ribbon")
        office = run_simulation("qwerty", "office")
        self.assertGreater(worn["faded_chars"], office["faded_chars"])
        self.assertGreaterEqual(worn["ribbon_replacements"], 1)
        self.assertEqual(office["ribbon_replacements"], 0)

    def test_long_document_ribbon_lifecycle(self):
        long_doc = run_simulation("qwerty", "long_document")
        office = run_simulation("qwerty", "office")
        self.assertGreater(long_doc["ribbon_reversals"], office["ribbon_reversals"])
        self.assertGreaterEqual(long_doc["ribbon_replacements"], 1)
        self.assertGreater(long_doc["faded_chars"], 0)
        self.assertGreater(long_doc["carriage_returns"], office["carriage_returns"])

    def test_carriage_returns_match_line_length(self):
        result = run_simulation("qwerty", "office")
        self.assertEqual(
            result["carriage_returns"], result["chars_attempted"] // 72
        )

    def test_effective_wpm_below_nominal(self):
        # Carriage returns, shifts, jams and ribbon work all cost time, so
        # effective speed never reaches the nominal keying speed.
        for scenario in SCENARIOS:
            result = run_simulation("qwerty", scenario)
            self.assertLess(result["effective_wpm"], result["nominal_wpm"])
            self.assertGreater(result["effective_wpm"], 0)

    def test_metric_invariants_all_combinations(self):
        for policy in POLICIES:
            for scenario in SCENARIOS:
                r = run_simulation(policy, scenario, seed=3)
                self.assertGreater(r["chars_attempted"], 0)
                self.assertLessEqual(r["chars_completed"], r["chars_attempted"])
                self.assertGreaterEqual(r["jams"], 0)
                self.assertAlmostEqual(
                    r["jam_rate_per_1000"],
                    1000 * r["jams"] / r["chars_attempted"],
                    places=2,
                )
                self.assertGreaterEqual(r["ink_remaining"], 0.0)
                self.assertLessEqual(r["ink_remaining"], 1.0)
                self.assertLessEqual(r["faded_chars"], r["chars_attempted"])
                self.assertGreater(r["total_time_s"], 0)


class LayoutComparisonTest(unittest.TestCase):
    def test_alphabetical_vs_qwerty_invariants(self):
        # No winner asserted: both face the identical trace, both complete
        # it, and their adjacency exposure is a property of the layout.
        qwerty = run_simulation("qwerty", "fast")
        alpha = run_simulation("alphabetical", "fast")
        self.assertEqual(qwerty["chars_attempted"], alpha["chars_attempted"])
        self.assertEqual(qwerty["chars_completed"], alpha["chars_completed"])
        self.assertEqual(qwerty["letter_digraphs"], alpha["letter_digraphs"])
        self.assertNotEqual(
            qwerty["adjacent_digraphs"], alpha["adjacent_digraphs"]
        )
        for r in (qwerty, alpha):
            self.assertGreaterEqual(r["adjacent_digraph_rate"], 0.0)
            self.assertLessEqual(r["adjacent_digraph_rate"], 1.0)


if __name__ == "__main__":
    unittest.main()
