import unittest

from pollinator import Simulation

KEYS = {"policy", "registry", "seed", "ticks", "coverage", "time_to_90",
        "contamination_rate", "cross_pollinations", "rejections",
        "accepted", "mean_knowledge"}


class SimulationTests(unittest.TestCase):
    def test_result_shape(self):
        result = Simulation().run()
        self.assertEqual(set(result), KEYS)
        self.assertEqual(result["policy"], "selective")
        self.assertFalse(result["registry"])
        self.assertEqual(result["seed"], 42)
        self.assertEqual(result["ticks"], 200)
        self.assertGreaterEqual(result["coverage"], 0.0)
        self.assertLessEqual(result["coverage"], 1.0)

    def test_deterministic_per_seed(self):
        self.assertEqual(Simulation(seed=7).run(), Simulation(seed=7).run())
        self.assertEqual(
            Simulation(seed=7, registry=True).run(),
            Simulation(seed=7, registry=True).run(),
        )

    def test_selective_spreads_target_and_mimic(self):
        # Target (fitness 0.9) crosses species under selective; so does
        # the contaminant mimicking fitness 0.95. Selective filters
        # low-fitness foreign config, not high-fitness mimicry.
        result = Simulation(policy="selective").run()
        self.assertGreaterEqual(result["coverage"], 0.9)
        self.assertIsNotNone(result["time_to_90"])
        self.assertGreater(result["contamination_rate"], 0.5)
        self.assertGreater(result["cross_pollinations"], 0)
        self.assertGreater(result["rejections"], 0)

    def test_no_contaminant_no_contamination(self):
        for policy in ("open", "selective", "strict"):
            result = Simulation(policy=policy, contaminant=False).run()
            self.assertEqual(result["contamination_rate"], 0.0)

    def test_open_has_no_rejections(self):
        result = Simulation(policy="open").run()
        self.assertEqual(result["rejections"], 0)
        self.assertGreaterEqual(result["coverage"], 0.9)

    def test_strict_contains_spread_to_origin_species(self):
        result = Simulation(policy="strict").run()
        # Target origin is one of four species: coverage capped near 1/4,
        # no cross-pollination, contamination contained likewise.
        self.assertLessEqual(result["coverage"], 0.25 + 1e-9)
        self.assertIsNone(result["time_to_90"])
        self.assertEqual(result["cross_pollinations"], 0)
        self.assertLessEqual(result["contamination_rate"], 0.25 + 1e-9)

    def test_registry_spreads_target_and_poison(self):
        result = Simulation(registry=True).run()
        self.assertEqual(result["coverage"], 1.0)
        self.assertIsNotNone(result["time_to_90"])
        self.assertEqual(result["contamination_rate"], 1.0)

    def test_registry_strict_still_contained(self):
        result = Simulation(registry=True, policy="strict").run()
        self.assertLessEqual(result["coverage"], 0.25 + 1e-9)
        self.assertEqual(result["cross_pollinations"], 0)

    def test_zero_ticks_only_seeds(self):
        result = Simulation(ticks=0).run()
        self.assertAlmostEqual(result["coverage"], 1 / 60)
        self.assertIsNone(result["time_to_90"])

    def test_validation(self):
        for kw in (dict(n_flowers=0), dict(n_species=0), dict(n_bees=-1),
                   dict(ticks=-1), dict(policy="permissive")):
            with self.assertRaises(ValueError, msg=str(kw)):
                Simulation(**kw)


if __name__ == "__main__":
    unittest.main()
