"""Codebase Ecosystem core model.

A codebase is modelled as a population of modules (organisms).  Each
generation modules age, gain or lose energy according to their fitness,
starve when their energy runs out, and -- in a *managed* ecosystem --
fit modules reproduce (spreading useful patterns, with mutation and
occasional speciation) while dead modules are pruned.  In a *static*
(unmanaged) ecosystem nothing is pruned and nothing reproduces: dead
code is retained, sizes drift upwards, and the dead fraction grows.

This is a simulation metaphor.  Fitness, energy and change cost are
modelled quantities, not measurements of real code value; in reality,
deleting apparently dead code requires proof that it is unreachable.

Standard library only.  All randomness flows through a seeded
``random.Random`` instance, so a given seed reproduces a run exactly.
"""

from __future__ import annotations

import math
import random
from collections import Counter
from dataclasses import dataclass

__all__ = ["Module", "Ecosystem", "fitness", "generate", "simulate"]

# --- Model constants (documented in SPEC.md by Slice B) -------------------
#: Usage below this counts as dead code.
DEAD_USAGE = 0.05
#: Fitness at which a module's energy is unchanged by selection alone.
ENERGY_BREAKEVEN_FITNESS = 0.10
#: Energy is capped so a long-lived elite cannot bank unbounded reserves.
MAX_ENERGY = 2.5
#: Minimum fitness for a module to be eligible to reproduce.
REPRODUCTION_MIN_FITNESS = 0.30
#: Minimum energy a parent must hold before reproducing.
REPRODUCTION_MIN_ENERGY = 1.2
#: Energy a parent spends producing one offspring.
REPRODUCTION_COST = 0.4
#: A dependency counts as "fit" for the cooperation bonus at/above this.
COOPERATION_MIN_FITNESS = 0.20
#: Maximum cooperation energy bonus per generation (all deps alive+fit).
COOPERATION_MAX_BONUS = 0.04
#: Combined mutation magnitude above which offspring form a new species.
SPECIATION_THRESHOLD = 0.35


@dataclass
class Module:
    """One module of a codebase, treated as an organism.

    Attributes:
        name: Unique module name.
        species: Species (module family / architectural kind) it belongs to.
        size: Size in lines of code.
        usage: How much the module is exercised, 0..1.  Near 0 = dead code.
        quality: How well it does its job when used, 0..1.
        age: Generations since the module appeared.
        energy: Reserves; the module starves when this reaches 0.
        alive: False once the module has starved or been culled.
        deps: Names of modules this module depends on.
    """

    name: str
    species: str
    size: int
    usage: float
    quality: float
    age: int = 0
    energy: float = 1.0
    alive: bool = True
    deps: tuple[str, ...] = ()


def fitness(m: Module) -> float:
    """Fitness of a module: ``usage * quality / (1 + size / 600)``.

    A module earns fitness by being used (``usage``) and being good at
    its job (``quality``); sheer size is a metabolic cost, so fitness is
    scaled down as ``size`` (LOC) grows -- a 600-line module keeps half
    the fitness of an otherwise identical tiny one.  Dead code
    (``usage`` ~ 0) therefore has fitness ~ 0 regardless of quality.
    The result lies in [0, 1).
    """
    return (m.usage * m.quality) / (1.0 + max(m.size, 0) / 600.0)


def _clamp01(value: float) -> float:
    return min(1.0, max(0.0, value))


class Ecosystem:
    """A population of modules evolving generation by generation.

    Args:
        modules: Initial population.  The list is copied, but the
            ``Module`` objects themselves are mutated in place, so a
            caller holding a reference can observe ageing and death.
        seed: Seed for the ecosystem's private RNG (deterministic runs).
        carrying_capacity: Maximum number of *living* modules the
            environment supports.  Defaults to 1.5x the initial
            population (minimum 10).  When the living population exceeds
            it, the lowest-fitness modules are culled (competition).
        managed: Managed ecosystems prune dead modules and let fit
            modules reproduce.  Static (``managed=False``) ecosystems do
            neither: dead code is retained, nothing spreads, and module
            sizes drift upwards each generation.
    """

    def __init__(
        self,
        modules,
        seed: int = 42,
        carrying_capacity: int | None = None,
        managed: bool = True,
    ) -> None:
        self.modules: list[Module] = list(modules)
        self.seed = seed
        self.rng = random.Random(seed)
        self.managed = bool(managed)
        self.generation = 0
        if carrying_capacity is None:
            carrying_capacity = max(10, int(len(self.modules) * 1.5))
        if carrying_capacity <= 0:
            raise ValueError("carrying_capacity must be positive")
        self.carrying_capacity = int(carrying_capacity)
        self._offspring_counter = 0

    # -- helpers -----------------------------------------------------------

    def _alive(self) -> list[Module]:
        return [m for m in self.modules if m.alive]

    def _cooperation_bonus(self, m: Module, by_name: dict[str, Module]) -> float:
        """Energy bonus from depending on alive, fit modules.

        The bonus scales with the fraction of ``m``'s dependencies that
        are alive and fit (fitness >= ``COOPERATION_MIN_FITNESS``), up to
        ``COOPERATION_MAX_BONUS`` per generation.  Depending on dead or
        unfit code earns nothing; a module with no deps earns nothing.
        """
        if not m.deps:
            return 0.0
        fit_deps = 0
        for dep_name in m.deps:
            dep = by_name.get(dep_name)
            if dep is not None and dep.alive and fitness(dep) >= COOPERATION_MIN_FITNESS:
                fit_deps += 1
        return COOPERATION_MAX_BONUS * (fit_deps / len(m.deps))

    def _reproduce(self) -> None:
        """Fit, energetic modules produce mutated offspring variants."""
        parents = [
            m
            for m in self._alive()
            if fitness(m) >= REPRODUCTION_MIN_FITNESS
            and m.energy >= REPRODUCTION_MIN_ENERGY
        ]
        # Fittest first, so selection pressure is explicit and the RNG
        # draw order is deterministic for a given population.
        parents.sort(key=fitness, reverse=True)
        offspring: list[Module] = []
        for parent in parents:
            # Reproduction probability grows with fitness (capped).
            if self.rng.random() >= min(0.5, fitness(parent) * 0.8):
                continue
            parent.energy -= REPRODUCTION_COST
            self._offspring_counter += 1
            n = self._offspring_counter

            # Mutation, with regression to the mean: a variant is
            # rarely quite as used or as polished as its parent, which
            # keeps selection meaningful instead of saturating at 1.0.
            new_usage = _clamp01(
                0.75 * parent.usage + 0.125 + self.rng.gauss(0.0, 0.09)
            )
            new_quality = _clamp01(
                0.75 * parent.quality + 0.15 + self.rng.gauss(0.0, 0.09)
            )
            size_factor = math.exp(self.rng.gauss(0.08, 0.18))
            new_size = max(60, int(round(parent.size * size_factor)))
            d_usage = new_usage - parent.usage
            d_quality = new_quality - parent.quality

            # Speciation: a large combined mutation is a new species,
            # not merely a variant of the parent's.
            mutation_magnitude = (
                abs(d_usage) + abs(d_quality) + abs(math.log(size_factor))
            )
            if mutation_magnitude > SPECIATION_THRESHOLD:
                species = f"{parent.species}-v{n}"
            else:
                species = parent.species

            offspring.append(
                Module(
                    name=f"{parent.name}~{n}",
                    species=species,
                    size=new_size,
                    usage=new_usage,
                    quality=new_quality,
                    age=0,
                    energy=1.0,
                    alive=True,
                    deps=parent.deps,
                )
            )
        self.modules.extend(offspring)

    def _compete(self) -> None:
        """Cull the lowest-fitness living modules above carrying capacity."""
        alive = self._alive()
        excess = len(alive) - self.carrying_capacity
        if excess <= 0:
            return
        alive.sort(key=fitness)  # weakest first
        for victim in alive[:excess]:
            victim.alive = False
            victim.energy = 0.0
        if self.managed:
            self.modules = [m for m in self.modules if m.alive]

    # -- core loop ----------------------------------------------------------

    def step(self) -> dict:
        """Advance one generation and return the resulting metrics.

        Order within a generation: ageing, cooperation bonus, energy
        gain/loss by fitness, starvation, pruning (managed only),
        reproduction with mutation/speciation (managed only), size drift
        (static only), and competition against the carrying capacity.
        """
        self.generation += 1
        by_name = {m.name: m for m in self.modules}

        for m in self._alive():
            m.age += 1
            bonus = self._cooperation_bonus(m, by_name)
            m.energy += (fitness(m) - ENERGY_BREAKEVEN_FITNESS) + bonus
            m.energy = min(m.energy, MAX_ENERGY)

        # Starvation: no reserves left, the module dies.  Dead code
        # (fitness ~ 0) loses ~0.10 energy per generation and starves
        # in roughly ten generations from a full reserve.
        for m in self._alive():
            if m.energy <= 0.0:
                m.energy = 0.0
                m.alive = False

        if self.managed:
            # Pruning: dead modules are removed from the codebase.
            self.modules = [m for m in self.modules if m.alive]
            for m in self._alive():
                m.size += int(round(m.size * 0.005))
            # Spreading: fit modules reproduce variants of themselves.
            self._reproduce()
        else:
            # Static: dead modules are retained (they accumulate), and
            # living modules bloat a little each generation.
            for m in self._alive():
                m.size += max(1, int(round(m.size * 0.02))) + self.rng.randint(0, 4)
                # Neglect: callers drift away from unmaintained modules.
                m.usage = max(0.0, m.usage - 0.002)

        self._compete()
        return self.metrics()

    def metrics(self) -> dict:
        """Health metrics for the current generation.

        Keys:
            population: Modules currently retained (living plus, in a
                static ecosystem, retained dead code; a managed
                ecosystem prunes the dead, so this is its living count).
            dead_fraction: Fraction of the population that is dead code:
                living modules with usage < 0.05, plus retained dead
                modules in a static ecosystem.
            diversity: Shannon diversity (natural log) over the species
                of living modules; 0 when nothing is alive or only one
                species survives.
            total_size: Total LOC of retained modules.
            mean_fitness: Mean fitness of living modules (0 if none).
            change_cost: Modelled cost of changing the codebase,
                ``total_size * (1 + dead_fraction) / max(diversity, 0.1)``.
                This is a model, not a measurement: bigger codebases cost
                more to change, dead code inflates that cost, and a more
                diverse (modular) ecosystem spreads the impact.
            generation: Current generation number.
        """
        population = len(self.modules)
        alive = self._alive()
        dead = sum(
            1 for m in self.modules if not m.alive or m.usage < DEAD_USAGE
        )
        dead_fraction = (dead / population) if population else 0.0

        diversity = 0.0
        if alive:
            counts = Counter(m.species for m in alive)
            total = len(alive)
            diversity = -sum(
                (c / total) * math.log(c / total) for c in counts.values()
            )

        total_size = sum(m.size for m in self.modules)
        mean_fitness = (
            sum(fitness(m) for m in alive) / len(alive) if alive else 0.0
        )
        change_cost = total_size * (1.0 + dead_fraction) / max(diversity, 0.1)

        return {
            "population": population,
            "dead_fraction": dead_fraction,
            "diversity": diversity,
            "total_size": total_size,
            "mean_fitness": mean_fitness,
            "change_cost": change_cost,
            "generation": self.generation,
        }


_SPECIES = ("core", "api", "ui", "data", "auth", "util", "worker", "legacy")


def generate(n: int = 60, seed: int = 42) -> list[Module]:
    """Generate a deterministic synthetic codebase of ``n`` modules.

    Several species are represented; roughly a fifth of the modules are
    dead code (usage < 0.05), the rest span mediocre to heavily used.
    Modules depend on a few earlier modules, so cooperation bonuses have
    something to act on.  Same ``(n, seed)`` always yields the same
    codebase.
    """
    if n <= 0:
        return []
    rng = random.Random(seed)
    modules: list[Module] = []
    for i in range(n):
        species = _SPECIES[rng.randrange(len(_SPECIES))]
        roll = rng.random()
        if roll < 0.20:
            usage = rng.uniform(0.0, 0.04)  # dead code
            quality = rng.uniform(0.10, 0.60)
        elif roll < 0.70:
            usage = rng.uniform(0.10, 0.70)
            quality = rng.uniform(0.25, 0.85)
        else:
            usage = rng.uniform(0.70, 1.00)
            quality = rng.uniform(0.50, 0.95)
        size = int(min(1200, max(30, rng.lognormvariate(5.3, 0.7))))
        deps: tuple[str, ...] = ()
        if modules:
            dep_count = rng.randint(0, min(2, len(modules)))
            if dep_count:
                deps = tuple(
                    rng.choice(modules).name for _ in range(dep_count)
                )
                # De-duplicate while keeping deterministic order.
                deps = tuple(dict.fromkeys(deps))
        modules.append(
            Module(
                name=f"{species}_{i:02d}",
                species=species,
                size=size,
                usage=round(usage, 4),
                quality=round(quality, 4),
                age=rng.randint(0, 20),
                energy=round(rng.uniform(0.7, 1.3), 4),
                alive=True,
                deps=deps,
            )
        )
    return modules


def simulate(
    managed: bool = True,
    generations: int = 60,
    seed: int = 42,
    n: int = 60,
) -> list[dict]:
    """Run a whole simulation and return per-generation metrics history.

    The history includes generation 0 (the freshly generated codebase,
    before any step) followed by one entry per generation, so it has
    ``generations + 1`` entries.  Deterministic for a given seed.
    """
    if generations < 0:
        raise ValueError("generations must be >= 0")
    eco = Ecosystem(generate(n=n, seed=seed), seed=seed, managed=managed)
    history = [eco.metrics()]
    for _ in range(generations):
        history.append(eco.step())
    return history
