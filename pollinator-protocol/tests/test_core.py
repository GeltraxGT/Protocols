import random
import unittest
from dataclasses import FrozenInstanceError

from pollinator import Bee, Flower, Grain


def grain(**kw):
    base = dict(id="g1", kind="idea", origin="species-a", fitness=0.9)
    base.update(kw)
    return Grain(**base)


class GrainTests(unittest.TestCase):
    def test_valid_and_frozen(self):
        g = grain()
        self.assertEqual(g.fitness, 0.9)
        self.assertFalse(g.harmful)
        with self.assertRaises(FrozenInstanceError):
            g.fitness = 0.1

    def test_validation(self):
        for kw in (dict(id=""), dict(origin=" "), dict(kind="pollen"),
                   dict(fitness=-0.1), dict(fitness=1.1),
                   dict(fitness="high"), dict(fitness=True),
                   dict(harmful="yes")):
            with self.assertRaises(ValueError, msg=str(kw)):
                grain(**kw)

    def test_fitness_bounds_inclusive(self):
        self.assertEqual(grain(fitness=0).fitness, 0.0)
        self.assertEqual(grain(fitness=1).fitness, 1.0)


class FlowerPolicyTests(unittest.TestCase):
    def flower(self, policy):
        return Flower(id="f1", species="species-a", policy=policy)

    def test_open_accepts_everything(self):
        f = self.flower("open")
        self.assertTrue(f.accepts(grain(origin="species-b", fitness=0.0)))

    def test_strict_own_species_only(self):
        f = self.flower("strict")
        self.assertTrue(f.accepts(grain(origin="species-a", fitness=0.0)))
        self.assertFalse(f.accepts(grain(origin="species-b", fitness=1.0)))

    def test_selective_threshold(self):
        f = self.flower("selective")
        self.assertTrue(f.accepts(grain(origin="species-a", fitness=0.0)))
        self.assertTrue(f.accepts(grain(origin="species-b", fitness=0.7)))
        self.assertFalse(f.accepts(grain(origin="species-b", fitness=0.69)))

    def test_harmful_flag_not_observable(self):
        # A contaminant mimicking high fitness passes selective; the
        # harmful ground-truth flag must not influence the decision.
        f = self.flower("selective")
        mimic = grain(kind="contaminant", origin="species-b",
                      fitness=0.95, harmful=True)
        self.assertTrue(f.accepts(mimic))
        self.assertEqual(f.receive(mimic), "contaminated")
        self.assertTrue(f.contaminated)
        self.assertIn(mimic.id, f.knowledge)

    def test_receive_outcomes(self):
        f = self.flower("strict")
        own = grain()
        self.assertEqual(f.receive(own), "accepted")
        self.assertEqual(f.receive(own), "known")
        foreign = grain(id="g2", origin="species-b")
        self.assertEqual(f.receive(foreign), "rejected")
        self.assertNotIn("g2", f.knowledge)
        self.assertFalse(f.contaminated)

    def test_invalid_policy(self):
        with self.assertRaises(ValueError):
            self.flower("permissive")


class BeeTests(unittest.TestCase):
    def test_visit_deposits_and_picks_up(self):
        rng = random.Random(1)
        target = grain()
        bee = Bee(id="b1", load=[target])
        flower = Flower(id="f1", species="species-b", policy="open")
        local = grain(id="g2", kind="config", origin="species-b", fitness=0.5)
        flower.receive(local)
        counts = bee.visit(flower, rng)
        self.assertEqual(counts["deposited"], 1)
        self.assertEqual(counts["cross"], 1)  # species-a grain into species-b
        self.assertEqual(counts["rejected"], 0)
        self.assertGreaterEqual(counts["picked"], 1)
        self.assertLessEqual(len(bee.load), bee.capacity)

    def test_visit_rejection_and_known(self):
        rng = random.Random(1)
        foreign = grain(origin="species-b", fitness=0.5)
        flower = Flower(id="f1", species="species-a", policy="selective")
        bee = Bee(id="b1", load=[foreign])
        counts = bee.visit(flower, rng)
        self.assertEqual(counts["rejected"], 1)
        self.assertEqual(counts["deposited"], 0)
        # Already-known grain is neither deposited nor rejected.
        flower.receive(grain(id="g9", origin="species-a"))
        bee2 = Bee(id="b2", load=[grain(id="g9", origin="species-a")])
        counts2 = bee2.visit(flower, rng)
        self.assertEqual(counts2["deposited"], 0)
        self.assertEqual(counts2["rejected"], 0)

    def test_capacity_respected(self):
        rng = random.Random(1)
        flower = Flower(id="f1", species="species-a", policy="open")
        for i in range(6):
            flower.receive(grain(id=f"g{i}", origin="species-a"))
        bee = Bee(id="b1", capacity=2)
        counts = bee.visit(flower, rng)
        self.assertEqual(counts["picked"], 2)
        self.assertEqual(len(bee.load), 2)

    def test_bee_validation(self):
        with self.assertRaises(ValueError):
            Bee(id="b1", capacity=-1)
        with self.assertRaises(ValueError):
            Bee(id="b1", capacity=1, load=[grain(), grain(id="g2")])
        with self.assertRaises(ValueError):
            Bee(id="b1", load=[grain(), grain()])


if __name__ == "__main__":
    unittest.main()
