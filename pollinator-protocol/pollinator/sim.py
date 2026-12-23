"""Deterministic simulation of pollinator vs central-registry spread.

A target beneficial grain (fitness 0.9) starts at one flower. Optionally a
contaminant grain mimicking high fitness (0.95, harmful) starts at another
flower. Each species also has a local config grain (fitness 0.5) that its
flowers start out knowing, so bees face capacity contention and selective
flowers reject foreign config while accepting the high-fitness target.

Registry mode replaces bees: every grain is submitted to a central
registry and, per tick, a bandwidth-limited number of flowers poll it and
are offered every grain they do not know (their own policy still applies).
A poisoned registry therefore spreads the contaminant as efficiently as
the target. Simulation only; deterministic per seed.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from .core import POLICIES, Bee, Flower, Grain

TARGET_ID = "target-idea"
CONTAMINANT_ID = "contaminant"


@dataclass
class Simulation:
    seed: int = 42
    n_flowers: int = 60
    n_species: int = 4
    n_bees: int = 12
    ticks: int = 200
    policy: str = "selective"
    contaminant: bool = True
    registry: bool = False

    def __post_init__(self) -> None:
        for name in ("n_flowers", "n_species", "n_bees", "ticks"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"{name} must be an int")
        if self.n_flowers < 1:
            raise ValueError("n_flowers must be >= 1")
        if self.n_species < 1:
            raise ValueError("n_species must be >= 1")
        if self.n_bees < 0:
            raise ValueError("n_bees must be >= 0")
        if self.ticks < 0:
            raise ValueError("ticks must be >= 0")
        if self.policy not in POLICIES:
            raise ValueError(f"policy must be one of {sorted(POLICIES)}, got {self.policy!r}")

    def _build(self):
        species = [f"species-{i}" for i in range(self.n_species)]
        flowers = [
            Flower(id=f"flower-{i}", species=species[i % self.n_species],
                   policy=self.policy)
            for i in range(self.n_flowers)
        ]
        config_grains = {
            sp: Grain(id=f"config-{sp}", kind="config", origin=sp, fitness=0.5)
            for sp in species
        }
        for flower in flowers:
            flower.receive(config_grains[flower.species])
        target = Grain(id=TARGET_ID, kind="idea", origin=species[0], fitness=0.9)
        flowers[0].receive(target)
        grains = [target, *config_grains.values()]
        if self.contaminant:
            origin = species[1] if self.n_species > 1 else species[0]
            bad = Grain(id=CONTAMINANT_ID, kind="contaminant", origin=origin,
                        fitness=0.95, harmful=True)
            seed_flower = flowers[1] if self.n_flowers > 1 else flowers[0]
            seed_flower.receive(bad)
            grains.append(bad)
        return flowers, grains

    def run(self) -> dict:
        rng = random.Random(self.seed)
        flowers, grains = self._build()
        totals = {"accepted": 0, "rejections": 0, "cross_pollinations": 0}

        def coverage() -> float:
            return sum(TARGET_ID in f.knowledge for f in flowers) / len(flowers)

        time_to_90 = 0 if coverage() >= 0.9 else None

        if self.registry:
            bandwidth = max(1, self.n_flowers // 20)
            order = list(range(len(flowers)))
            rng.shuffle(order)
            cursor = 0
            attempted = {f.id: set() for f in flowers}
            for tick in range(1, self.ticks + 1):
                for _ in range(bandwidth):
                    flower = flowers[order[cursor % len(order)]]
                    cursor += 1
                    for grain in grains:
                        if grain.id in flower.knowledge:
                            continue
                        if grain.id in attempted[flower.id]:
                            continue
                        attempted[flower.id].add(grain.id)
                        result = flower.receive(grain)
                        if result in ("accepted", "contaminated"):
                            totals["accepted"] += 1
                            if grain.origin != flower.species:
                                totals["cross_pollinations"] += 1
                        elif result == "rejected":
                            totals["rejections"] += 1
                if time_to_90 is None and coverage() >= 0.9:
                    time_to_90 = tick
        else:
            bees = [Bee(id=f"bee-{i}") for i in range(self.n_bees)]
            for tick in range(1, self.ticks + 1):
                for bee in bees:
                    flower = flowers[rng.randrange(len(flowers))]
                    counts = bee.visit(flower, rng)
                    totals["accepted"] += counts["deposited"]
                    totals["rejections"] += counts["rejected"]
                    totals["cross_pollinations"] += counts["cross"]
                if time_to_90 is None and coverage() >= 0.9:
                    time_to_90 = tick

        return {
            "policy": self.policy,
            "registry": self.registry,
            "seed": self.seed,
            "ticks": self.ticks,
            "coverage": coverage(),
            "time_to_90": time_to_90,
            "contamination_rate": (
                sum(f.contaminated for f in flowers) / len(flowers)
            ),
            "cross_pollinations": totals["cross_pollinations"],
            "rejections": totals["rejections"],
            "accepted": totals["accepted"],
            "mean_knowledge": (
                sum(len(f.knowledge) for f in flowers) / len(flowers)
            ),
        }
