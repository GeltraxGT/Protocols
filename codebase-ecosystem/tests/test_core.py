"""Tests for the ecosystem core (Slice A)."""

import math
import unittest

from ecosystem import Ecosystem, Module, fitness, generate, simulate

METRIC_KEYS = {
    "population",
    "dead_fraction",
    "diversity",
    "total_size",
    "mean_fitness",
    "change_cost",
    "generation",
}


def module(name="m", species="core", size=100, usage=0.8, quality=0.8, **kw):
    return Module(name=name, species=species, size=size,
                  usage=usage, quality=quality, **kw)


class TestFitness(unittest.TestCase):
    def test_dead_code_fitness_near_zero(self):
        self.assertAlmostEqual(fitness(module(usage=0.0, quality=1.0)), 0.0)
        self.assertLess(fitness(module(usage=0.01, quality=1.0)), 0.01)

    def test_formula(self):
        m = module(size=600, usage=0.8, quality=0.5)
        self.assertAlmostEqual(fitness(m), 0.8 * 0.5 / 2.0)

    def test_size_scales_fitness_down(self):
        small = fitness(module(size=50))
        large = fitness(module(size=2000))
        self.assertGreater(small, large)

    def test_usage_and_quality_raise_fitness(self):
        base = fitness(module(usage=0.5, quality=0.5))
        self.assertGreater(fitness(module(usage=0.9, quality=0.5)), base)
        self.assertGreater(fitness(module(usage=0.5, quality=0.9)), base)

    def test_fitness_in_unit_range(self):
        for m in generate(200, seed=3):
            self.assertGreaterEqual(fitness(m), 0.0)
            self.assertLess(fitness(m), 1.0)


class TestGenerate(unittest.TestCase):
    def test_deterministic(self):
        a = generate(60, seed=42)
        b = generate(60, seed=42)
        self.assertEqual(
            [(m.name, m.species, m.size, m.usage, m.quality, m.deps) for m in a],
            [(m.name, m.species, m.size, m.usage, m.quality, m.deps) for m in b],
        )

    def test_different_seed_differs(self):
        a = [(m.name, m.size, m.usage) for m in generate(60, seed=1)]
        b = [(m.name, m.size, m.usage) for m in generate(60, seed=2)]
        self.assertNotEqual(a, b)

    def test_several_species_and_some_dead(self):
        mods = generate(60, seed=42)
        self.assertEqual(len(mods), 60)
        self.assertGreaterEqual(len({m.species for m in mods}), 4)
        self.assertTrue(any(m.usage < 0.05 for m in mods))
        self.assertTrue(any(m.usage > 0.7 for m in mods))

    def test_fields_in_range_and_names_unique(self):
        mods = generate(80, seed=9)
        self.assertEqual(len({m.name for m in mods}), 80)
        names = {m.name for m in mods}
        for m in mods:
            self.assertGreater(m.size, 0)
            self.assertTrue(0.0 <= m.usage <= 1.0)
            self.assertTrue(0.0 <= m.quality <= 1.0)
            self.assertTrue(m.alive)
            for dep in m.deps:
                self.assertIn(dep, names)
                self.assertNotEqual(dep, m.name)

    def test_empty(self):
        self.assertEqual(generate(0), [])


class TestStepAndStarvation(unittest.TestCase):
    def test_dead_module_starves_and_is_pruned_when_managed(self):
        dead = module(name="dead", usage=0.0, quality=0.5)
        alive = module(name="alive", usage=0.9, quality=0.9)
        eco = Ecosystem([dead, alive], seed=42, managed=True)
        for _ in range(30):
            eco.step()
        self.assertFalse(dead.alive)
        self.assertNotIn(dead, eco.modules)  # pruned
        self.assertIn(alive, eco.modules)

    def test_ageing_and_generation(self):
        m = module(age=5)
        eco = Ecosystem([m], seed=1)
        metrics = eco.step()
        self.assertEqual(m.age, 6)
        self.assertEqual(metrics["generation"], 1)
        eco.step()
        self.assertEqual(eco.generation, 2)

    def test_fit_module_gains_energy_unfit_loses(self):
        fit = module(name="fit", usage=1.0, quality=1.0, size=50)
        unfit = module(name="unfit", usage=0.05, quality=0.2, size=900)
        eco = Ecosystem([fit, unfit], seed=1)
        eco.step()
        self.assertGreater(fit.energy, 1.0)
        self.assertLess(unfit.energy, 1.0)


class TestManagedVsStatic(unittest.TestCase):
    def test_static_retains_dead_and_never_reproduces(self):
        dead = module(name="dead", usage=0.0, quality=0.5)
        fit = module(name="fit", usage=0.95, quality=0.95, size=60)
        eco = Ecosystem([dead, fit], seed=42, managed=False)
        for _ in range(30):
            eco.step()
        self.assertFalse(dead.alive)
        self.assertIn(dead, eco.modules)  # retained: dead code accumulates
        self.assertEqual(len(eco.modules), 2)  # no reproduction
        self.assertGreater(eco.metrics()["dead_fraction"], 0.0)

    def test_static_sizes_drift_up(self):
        m = module(size=200, usage=0.9, quality=0.9)
        eco = Ecosystem([m], seed=42, managed=False)
        eco.step()
        self.assertGreater(m.size, 200)

    def test_static_accumulates_more_dead_than_managed(self):
        managed = simulate(managed=True, generations=60, seed=42)
        static = simulate(managed=False, generations=60, seed=42)
        self.assertGreater(
            static[-1]["dead_fraction"], managed[-1]["dead_fraction"]
        )
        self.assertGreater(static[-1]["dead_fraction"], 0.25)
        self.assertLess(managed[-1]["dead_fraction"], 0.1)

    def test_managed_change_cost_below_static(self):
        managed = simulate(managed=True, generations=60, seed=42)
        static = simulate(managed=False, generations=60, seed=42)
        self.assertLess(managed[-1]["change_cost"], static[-1]["change_cost"])
        self.assertLess(managed[-1]["total_size"], static[-1]["total_size"])


class TestReproductionAndSpeciation(unittest.TestCase):
    def test_reproduction_occurs_when_managed(self):
        parents = [
            module(name=f"p{i}", usage=0.95, quality=0.95, size=60,
                   energy=2.0)
            for i in range(10)
        ]
        eco = Ecosystem(parents, seed=42, managed=True,
                        carrying_capacity=200)
        for _ in range(10):
            eco.step()
        offspring = [m for m in eco.modules if "~" in m.name]
        self.assertTrue(offspring, "expected offspring variants")
        self.assertGreater(len(eco.modules), 10)

    def test_offspring_are_mutated_variants(self):
        parents = [
            module(name=f"p{i}", usage=0.95, quality=0.95, size=60,
                   energy=2.0)
            for i in range(10)
        ]
        eco = Ecosystem(parents, seed=7, managed=True,
                        carrying_capacity=500)
        for _ in range(15):
            eco.step()
        offspring = [m for m in eco.modules if "~" in m.name]
        self.assertTrue(offspring)
        # Mutation: not every offspring is a clone of its parent.
        self.assertTrue(
            any(m.usage != 0.95 or m.quality != 0.95 or m.size != 60
                for m in offspring)
        )
        for m in offspring:
            self.assertTrue(0.0 <= m.usage <= 1.0)
            self.assertTrue(0.0 <= m.quality <= 1.0)
            self.assertGreaterEqual(m.size, 60)

    def test_speciation_occurs(self):
        eco = Ecosystem(generate(60, seed=42), seed=42, managed=True)
        initial_species = {m.species for m in eco.modules}
        for _ in range(60):
            eco.step()
        species = {m.species for m in eco.modules}
        new_species = species - initial_species
        self.assertTrue(new_species, "expected speciation over 60 generations")
        # New species are named as variants of their parent species.
        self.assertTrue(any("-v" in s for s in new_species))


class TestCooperation(unittest.TestCase):
    def test_fit_dependency_grants_energy_bonus(self):
        dep = module(name="dep", usage=0.95, quality=0.95, size=60)
        with_dep = module(name="with", usage=0.4, quality=0.5, deps=("dep",))
        eco_a = Ecosystem([dep, with_dep], seed=1, managed=True)
        eco_a.step()

        dep2 = module(name="dep", usage=0.95, quality=0.95, size=60)
        without = module(name="with", usage=0.4, quality=0.5)
        eco_b = Ecosystem([dep2, without], seed=1, managed=True)
        eco_b.step()

        self.assertGreater(with_dep.energy, without.energy)

    def test_dead_dependency_grants_no_bonus(self):
        dead_dep = module(name="dep", usage=0.0, quality=0.1)
        dependent = module(name="d", usage=0.4, quality=0.5, deps=("dep",))
        eco_a = Ecosystem([dead_dep, dependent], seed=1, managed=True)
        eco_a.step()

        solo = module(name="d", usage=0.4, quality=0.5)
        eco_b = Ecosystem([solo], seed=1, managed=True)
        eco_b.step()

        self.assertAlmostEqual(dependent.energy, solo.energy)


class TestCarryingCapacity(unittest.TestCase):
    def test_population_respects_capacity_when_managed(self):
        eco = Ecosystem(generate(60, seed=42), seed=42, managed=True,
                        carrying_capacity=70)
        for _ in range(60):
            metrics = eco.step()
            self.assertLessEqual(metrics["population"], 70)

    def test_competition_culls_lowest_fitness(self):
        mods = [module(name=f"m{i}", usage=0.1 + 0.08 * i, quality=0.9,
                       size=50, energy=2.0) for i in range(10)]
        eco = Ecosystem(mods, seed=1, managed=True, carrying_capacity=5)
        eco.step()
        alive = [m for m in eco.modules if m.alive]
        self.assertLessEqual(len(alive), 5)
        # The weakest module does not survive the cull.
        self.assertNotIn("m0", {m.name for m in alive})

    def test_default_capacity_is_one_and_a_half_population(self):
        eco = Ecosystem(generate(60, seed=42), seed=42)
        self.assertEqual(eco.carrying_capacity, 90)

    def test_invalid_capacity_rejected(self):
        with self.assertRaises(ValueError):
            Ecosystem([module()], carrying_capacity=0)


class TestMetrics(unittest.TestCase):
    def test_keys_and_ranges(self):
        eco = Ecosystem(generate(60, seed=42), seed=42)
        for _ in range(20):
            metrics = eco.step()
            self.assertEqual(set(metrics), METRIC_KEYS)
            self.assertGreaterEqual(metrics["population"], 0)
            self.assertTrue(0.0 <= metrics["dead_fraction"] <= 1.0)
            self.assertGreaterEqual(metrics["diversity"], 0.0)
            self.assertGreaterEqual(metrics["total_size"], 0)
            self.assertTrue(0.0 <= metrics["mean_fitness"] < 1.0)
            self.assertGreaterEqual(metrics["change_cost"], 0.0)

    def test_dead_fraction_counts_low_usage(self):
        mods = [module(name="a", usage=0.0), module(name="b", usage=0.01),
                module(name="c", usage=0.9), module(name="d", usage=0.9)]
        eco = Ecosystem(mods, seed=1)
        self.assertAlmostEqual(eco.metrics()["dead_fraction"], 0.5)

    def test_diversity_shannon(self):
        one_species = [module(name=f"m{i}", species="core") for i in range(4)]
        eco = Ecosystem(one_species, seed=1)
        self.assertAlmostEqual(eco.metrics()["diversity"], 0.0)

        two_species = [module(name="a", species="core"),
                       module(name="b", species="api")]
        eco = Ecosystem(two_species, seed=1)
        self.assertAlmostEqual(eco.metrics()["diversity"], math.log(2))

    def test_change_cost_formula(self):
        eco = Ecosystem(generate(60, seed=42), seed=42)
        metrics = eco.metrics()
        expected = (
            metrics["total_size"]
            * (1 + metrics["dead_fraction"])
            / max(metrics["diversity"], 0.1)
        )
        self.assertAlmostEqual(metrics["change_cost"], expected)

    def test_empty_ecosystem_metrics(self):
        eco = Ecosystem([], seed=1)
        metrics = eco.step()
        self.assertEqual(metrics["population"], 0)
        self.assertEqual(metrics["dead_fraction"], 0.0)
        self.assertEqual(metrics["diversity"], 0.0)
        self.assertEqual(metrics["mean_fitness"], 0.0)


class TestSimulate(unittest.TestCase):
    def test_history_includes_generation_zero(self):
        history = simulate(managed=True, generations=60, seed=42)
        self.assertEqual(len(history), 61)
        self.assertEqual(history[0]["generation"], 0)
        self.assertEqual(history[-1]["generation"], 60)
        self.assertEqual([h["generation"] for h in history], list(range(61)))

    def test_deterministic_for_same_seed(self):
        self.assertEqual(simulate(seed=42), simulate(seed=42))
        self.assertEqual(
            simulate(managed=False, seed=5), simulate(managed=False, seed=5)
        )

    def test_different_seed_differs(self):
        self.assertNotEqual(simulate(seed=1), simulate(seed=2))

    def test_zero_generations(self):
        history = simulate(generations=0, seed=42)
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["population"], 60)

    def test_custom_n(self):
        history = simulate(generations=5, seed=42, n=25)
        self.assertEqual(history[0]["population"], 25)

    def test_negative_generations_rejected(self):
        with self.assertRaises(ValueError):
            simulate(generations=-1)


if __name__ == "__main__":
    unittest.main()
