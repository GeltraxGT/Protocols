"""Core tests for Mirage Protocol (research toy, not a security product)."""

import json
import unittest

from mirage import (
    POLICIES,
    SCENARIOS,
    container_size,
    plain_size,
    run_simulation,
    run_trace,
    toy_open,
    toy_seal,
)

CONTRACT_METRICS = (
    "overhead_ratio",
    "decoy_believability",
    "decoy_believability_final",
    "decoy_believability_min",
    "detection_probability",
    "metadata_leak",
    "maintenance_cost",
    "usability_cost",
    "real_delivered",
    "decoy_presented",
)


class TestContractSurface(unittest.TestCase):
    def test_policies_and_scenarios(self):
        self.assertEqual(POLICIES, ("plain", "deniable", "deniable_mirage"))
        self.assertEqual(
            SCENARIOS,
            ("casual", "coercion", "forensic", "long_term", "metadata_rich"))

    def test_all_combinations_produce_contract_metrics(self):
        for policy in POLICIES:
            for scenario in SCENARIOS:
                with self.subTest(policy=policy, scenario=scenario):
                    result = run_simulation(policy, scenario)
                    for metric in CONTRACT_METRICS:
                        self.assertIn(metric, result)
                    self.assertEqual(result["policy"], policy)
                    self.assertEqual(result["scenario"], scenario)
                    json.dumps(result)  # must be JSON-serialisable

    def test_metric_bounds(self):
        for policy in POLICIES:
            for scenario in SCENARIOS:
                r = run_simulation(policy, scenario, seed=7)
                self.assertGreaterEqual(r["overhead_ratio"], 1.0)
                for key in ("decoy_believability_final",
                            "decoy_believability_min",
                            "detection_probability",
                            "metadata_leak",
                            "usability_cost",
                            "behavioural_mismatch"):
                    self.assertGreaterEqual(r[key], 0.0, key)
                    self.assertLessEqual(r[key], 1.0, key)
                self.assertLessEqual(r["decoy_believability_min"],
                                     r["decoy_believability_final"] + 1.0)
                self.assertGreaterEqual(r["maintenance_cost"], 0)
                self.assertGreater(r["real_delivered"], 0)

    def test_believability_alias_is_final(self):
        r = run_simulation("deniable", "coercion")
        self.assertEqual(r["decoy_believability"],
                         r["decoy_believability_final"])


class TestDeterminismAndDemand(unittest.TestCase):
    def test_deterministic_per_seed(self):
        a = run_simulation("deniable_mirage", "forensic", seed=123)
        b = run_simulation("deniable_mirage", "forensic", seed=123)
        self.assertEqual(a, b)
        self.assertEqual(run_trace("deniable", "long_term", seed=5),
                         run_trace("deniable", "long_term", seed=5))

    def test_different_seeds_differ(self):
        a = run_simulation("plain", "casual", seed=1)
        b = run_simulation("plain", "casual", seed=2)
        self.assertNotEqual(a["demand_fingerprint"],
                            b["demand_fingerprint"])

    def test_identical_demand_across_policies(self):
        for scenario in SCENARIOS:
            results = [run_simulation(p, scenario, seed=42)
                       for p in POLICIES]
            fingerprints = {r["demand_fingerprint"] for r in results}
            delivered = {r["real_delivered"] for r in results}
            real_bytes = {r["real_bytes"] for r in results}
            self.assertEqual(len(fingerprints), 1, scenario)
            self.assertEqual(len(delivered), 1, scenario)
            self.assertEqual(len(real_bytes), 1, scenario)

    def test_identical_demand_across_scenarios_same_ticks(self):
        results = [run_simulation("plain", s, seed=9, ticks=50)
                   for s in SCENARIOS]
        self.assertEqual(len({r["demand_fingerprint"] for r in results}), 1)

    def test_default_ticks_long_term_is_longest(self):
        ticks = {s: run_simulation("plain", s)["ticks"] for s in SCENARIOS}
        self.assertEqual(ticks["long_term"], max(ticks.values()))
        self.assertGreater(ticks["long_term"], 300)


class TestHonestTradeoffs(unittest.TestCase):
    def test_overhead_ordering(self):
        for scenario in SCENARIOS:
            plain = run_simulation("plain", scenario)
            deniable = run_simulation("deniable", scenario)
            mirage = run_simulation("deniable_mirage", scenario)
            self.assertEqual(plain["overhead_ratio"], 1.0)
            self.assertGreater(deniable["overhead_ratio"], 1.5)
            self.assertGreater(mirage["overhead_ratio"],
                               deniable["overhead_ratio"] + 1.0)

    def test_plain_has_no_decoy_no_maintenance_no_cover(self):
        r = run_simulation("plain", "forensic")
        self.assertEqual(r["decoy_believability_final"], 0.0)
        self.assertEqual(r["maintenance_cost"], 0)
        self.assertEqual(r["cover_bytes"], 0)
        self.assertEqual(r["decoy_bytes"], 0)
        self.assertFalse(r["decoy_presented"])

    def test_usability_ordering(self):
        plain = run_simulation("plain", "casual")
        deniable = run_simulation("deniable", "casual")
        mirage = run_simulation("deniable_mirage", "casual")
        self.assertLess(plain["usability_cost"], deniable["usability_cost"])
        self.assertLess(deniable["usability_cost"], mirage["usability_cost"])

    def test_maintenance_cost_only_for_decoy_policies(self):
        for scenario in SCENARIOS:
            self.assertGreater(
                run_simulation("deniable", scenario)["maintenance_cost"], 0)
            # Cover traffic does not maintain the decoy: identical upkeep.
            self.assertEqual(
                run_simulation("deniable", scenario)["maintenance_cost"],
                run_simulation("deniable_mirage", scenario)["maintenance_cost"])

    def test_mirage_reduces_but_does_not_eliminate_metadata_leak(self):
        plain = run_simulation("plain", "metadata_rich")
        deniable = run_simulation("deniable", "metadata_rich")
        mirage = run_simulation("deniable_mirage", "metadata_rich")
        self.assertGreater(plain["metadata_leak"], 0.8)
        self.assertLess(mirage["metadata_leak"], deniable["metadata_leak"])
        self.assertLess(mirage["metadata_leak"], plain["metadata_leak"])
        # Honest floor: constant-rate cover still leaks timing/volume.
        self.assertGreater(mirage["metadata_leak"], 0.25)

    def test_decoy_volume_alone_barely_helps_metadata(self):
        plain = run_simulation("plain", "metadata_rich")
        deniable = run_simulation("deniable", "metadata_rich")
        self.assertGreater(deniable["metadata_leak"],
                           plain["metadata_leak"] - 0.3)

    def test_cover_traffic_is_constant_rate(self):
        trace = run_trace("deniable_mirage", "casual", ticks=30)["trace"]
        cover = {row["cover_bytes"] for row in trace}
        self.assertEqual(len(cover), 1)
        self.assertGreater(cover.pop(), 0)


class TestBelievabilityDecay(unittest.TestCase):
    def test_long_term_believability_collapses(self):
        casual = run_simulation("deniable", "casual")
        long_term = run_simulation("deniable", "long_term")
        self.assertGreater(casual["decoy_believability_min"], 0.7)
        self.assertLess(long_term["decoy_believability_min"], 0.4)
        self.assertLess(long_term["decoy_believability_final"],
                        casual["decoy_believability_final"] - 0.3)

    def test_long_term_collapse_across_seeds(self):
        for seed in (1, 7, 42, 99, 2024):
            long_term = run_simulation("deniable", "long_term", seed=seed)
            self.assertLess(long_term["decoy_believability_min"], 0.45,
                            f"seed {seed}")

    def test_maintenance_fatigue_long_term(self):
        # Upkeep per tick over a year is far below short-run upkeep.
        casual = run_simulation("deniable", "casual")
        long_term = run_simulation("deniable", "long_term")
        self.assertLess(long_term["maintenance_per_tick"],
                        casual["maintenance_per_tick"] * 0.6)
        self.assertGreater(long_term["stale_ticks_max"],
                           casual["stale_ticks_max"])

    def test_believability_decays_on_unmaintained_ticks(self):
        trace = run_trace("deniable", "long_term")["trace"]
        decays = [
            (a, b) for a, b in zip(trace, trace[1:])
            if not b["maintained"]
        ]
        self.assertTrue(decays)
        for before, after in decays:
            self.assertLessEqual(after["believability"],
                                 before["believability"] + 1e-9)

    def test_mirage_does_not_fix_believability(self):
        deniable = run_simulation("deniable", "long_term")
        mirage = run_simulation("deniable_mirage", "long_term")
        self.assertEqual(deniable["decoy_believability_final"],
                         mirage["decoy_believability_final"])


class TestDetection(unittest.TestCase):
    def test_plain_exposed_under_coercion_and_forensic(self):
        coercion = run_simulation("plain", "coercion")
        forensic = run_simulation("plain", "forensic")
        casual = run_simulation("plain", "casual")
        self.assertGreater(forensic["detection_probability"], 0.8)
        self.assertGreater(coercion["detection_probability"],
                           casual["detection_probability"] + 0.3)

    def test_believable_decoy_helps_under_coercion(self):
        plain = run_simulation("plain", "coercion")
        deniable = run_simulation("deniable", "coercion")
        self.assertLess(deniable["detection_probability"],
                        plain["detection_probability"] - 0.2)
        self.assertTrue(deniable["decoy_presented"])

    def test_forensic_detection_beats_coercion_detection(self):
        coercion = run_simulation("deniable", "coercion")
        forensic = run_simulation("deniable", "forensic")
        self.assertGreater(forensic["detection_probability"],
                           coercion["detection_probability"] + 0.1)
        self.assertTrue(forensic["decoy_presented"])

    def test_long_term_deniability_evaporates(self):
        # After a year of decay the decoy protects about as well as
        # having no decoy at all -- the central honest loss.
        plain = run_simulation("plain", "long_term")
        deniable = run_simulation("deniable", "long_term")
        self.assertGreater(deniable["detection_probability"], 0.4)
        self.assertAlmostEqual(deniable["detection_probability"],
                               plain["detection_probability"], delta=0.15)

    def test_mirage_helps_detection_only_via_metadata(self):
        deniable = run_simulation("deniable", "metadata_rich")
        mirage = run_simulation("deniable_mirage", "metadata_rich")
        self.assertLess(mirage["detection_probability"],
                        deniable["detection_probability"])
        self.assertGreater(mirage["detection_probability"], 0.15)

    def test_decoy_presented_only_when_demanded(self):
        for scenario in ("casual", "long_term", "metadata_rich"):
            self.assertFalse(
                run_simulation("deniable", scenario)["decoy_presented"],
                scenario)
        for scenario in ("coercion", "forensic"):
            self.assertTrue(
                run_simulation("deniable_mirage", scenario)["decoy_presented"],
                scenario)


class TestTrace(unittest.TestCase):
    def test_trace_shape_and_summary_consistency(self):
        result = run_trace("deniable_mirage", "metadata_rich", seed=3,
                           ticks=40)
        self.assertEqual(len(result["trace"]), 40)
        self.assertEqual(result["ticks"], 40)
        self.assertEqual(
            result["summary"],
            run_simulation("deniable_mirage", "metadata_rich", seed=3,
                           ticks=40))
        json.dumps(result)

    def test_trace_cumulative_bytes_monotonic_and_consistent(self):
        result = run_trace("deniable", "forensic", ticks=50)
        cumulative = [row["cumulative_bytes"] for row in result["trace"]]
        self.assertEqual(cumulative, sorted(cumulative))
        self.assertEqual(cumulative[-1], result["summary"]["total_bytes"])
        self.assertEqual(
            sum(row["real_messages"] for row in result["trace"]),
            result["summary"]["real_delivered"])

    def test_trace_ticks_numbered_from_zero(self):
        trace = run_trace("plain", "casual", ticks=5)["trace"]
        self.assertEqual([row["tick"] for row in trace], [0, 1, 2, 3, 4])


class TestValidation(unittest.TestCase):
    def test_unknown_policy_and_scenario(self):
        with self.assertRaises(ValueError):
            run_simulation("stealth", "casual")
        with self.assertRaises(ValueError):
            run_simulation("plain", "airport")
        with self.assertRaises(ValueError):
            run_trace("plain", "airport")

    def test_bad_ticks(self):
        for bad in (0, -1):
            with self.assertRaises(ValueError):
                run_simulation("plain", "casual", ticks=bad)
        with self.assertRaises(TypeError):
            run_simulation("plain", "casual", ticks=2.5)
        with self.assertRaises(TypeError):
            run_simulation("plain", "casual", ticks=True)

    def test_bad_seed(self):
        with self.assertRaises(TypeError):
            run_simulation("plain", "casual", seed="42")
        with self.assertRaises(TypeError):
            run_simulation("plain", "casual", seed=True)

    def test_single_tick(self):
        r = run_simulation("deniable", "casual", ticks=1)
        self.assertEqual(r["ticks"], 1)
        self.assertGreaterEqual(r["overhead_ratio"], 1.0)


class TestToyContainer(unittest.TestCase):
    """Toy layering only -- labelled not-cryptography in the module."""

    def test_roundtrip_real_and_decoy(self):
        blob = toy_seal(b"real message", b"innocent decoy",
                        b"real-key", b"decoy-key")
        self.assertEqual(toy_open(blob, b"real-key", "real"),
                         b"real message")
        self.assertEqual(toy_open(blob, b"decoy-key", "decoy"),
                         b"innocent decoy")

    def test_empty_and_long_messages(self):
        blob = toy_seal(b"", b"x" * 5000, b"k1", b"k2")
        self.assertEqual(toy_open(blob, b"k1", "real"), b"")
        self.assertEqual(toy_open(blob, b"k2", "decoy"), b"x" * 5000)

    def test_container_overhead_vs_plain(self):
        real, decoy = b"a" * 100, b"b" * 100
        blob = toy_seal(real, decoy, b"k1", b"k2")
        self.assertEqual(len(blob), container_size(real, decoy))
        self.assertGreater(len(blob), 2 * plain_size(real))

    def test_slots_equal_size_hides_which_is_longer(self):
        a = toy_seal(b"a" * 10, b"b" * 200, b"k1", b"k2")
        b = toy_seal(b"a" * 200, b"b" * 10, b"k1", b"k2")
        self.assertEqual(len(a), len(b))

    def test_wrong_key_does_not_return_message(self):
        blob = toy_seal(b"real message", b"decoy", b"real-key", b"decoy-key")
        try:
            opened = toy_open(blob, b"wrong-key", "real")
        except ValueError:
            opened = None  # implausible length prefix: no authentication
        self.assertNotEqual(opened, b"real message")

    def test_same_key_rejected_and_bad_inputs(self):
        with self.assertRaises(ValueError):
            toy_seal(b"a", b"b", b"same", b"same")
        with self.assertRaises(TypeError):
            toy_seal("text", b"b", b"k1", b"k2")
        blob = toy_seal(b"a", b"b", b"k1", b"k2")
        with self.assertRaises(ValueError):
            toy_open(blob, b"k1", "hidden")
        with self.assertRaises(ValueError):
            toy_open(b"not a container at all........", b"k1", "real")
        with self.assertRaises(ValueError):
            toy_open(blob[:-1], b"k1", "real")


if __name__ == "__main__":
    unittest.main()
