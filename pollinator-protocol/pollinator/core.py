"""Core model for the Pollinator Protocol simulation.

Flowers are isolated services, bees are agents that carry context grains
between them, and grains are the context units being carried. This is a
simulation: no real services are contacted.

Honesty note: ``Grain.harmful`` is ground truth used only for metrics.
Flowers never inspect it; acceptance decisions use observable fields
(origin species and fitness) only, so a contaminant that mimics high
fitness can pass a selective flower.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

KINDS = frozenset({"idea", "config", "contaminant"})
POLICIES = frozenset({"open", "selective", "strict"})
SELECTIVE_FITNESS_THRESHOLD = 0.7


def _require_nonempty_str(name: str, value: object) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


@dataclass(frozen=True)
class Grain:
    """A context unit carried between flowers.

    ``fitness`` is the observable quality signal (0..1). ``harmful`` is
    ground truth for metrics only and is never consulted by flowers.
    """

    id: str
    kind: str
    origin: str
    fitness: float
    harmful: bool = False

    def __post_init__(self) -> None:
        _require_nonempty_str("id", self.id)
        _require_nonempty_str("origin", self.origin)
        if self.kind not in KINDS:
            raise ValueError(f"kind must be one of {sorted(KINDS)}, got {self.kind!r}")
        if isinstance(self.fitness, bool) or not isinstance(self.fitness, (int, float)):
            raise ValueError("fitness must be a number in [0, 1]")
        if not 0.0 <= float(self.fitness) <= 1.0:
            raise ValueError("fitness must be in [0, 1]")
        object.__setattr__(self, "fitness", float(self.fitness))
        if not isinstance(self.harmful, bool):
            raise ValueError("harmful must be a bool")


@dataclass
class Flower:
    """An isolated service with a species, a knowledge set, and a policy.

    ``knowledge`` holds grain ids the flower knows. Grain objects it has
    accepted are retained internally so visiting bees can pick them up.
    """

    id: str
    species: str
    policy: str = "selective"
    knowledge: set = field(default_factory=set)
    contaminated: bool = False
    _grains: dict = field(default_factory=dict, repr=False, compare=False)

    def __post_init__(self) -> None:
        _require_nonempty_str("id", self.id)
        _require_nonempty_str("species", self.species)
        if self.policy not in POLICIES:
            raise ValueError(f"policy must be one of {sorted(POLICIES)}, got {self.policy!r}")
        if not isinstance(self.knowledge, set):
            self.knowledge = set(self.knowledge)

    def accepts(self, grain: Grain) -> bool:
        """Decide from observable fields only (origin, fitness).

        open: accept everything. strict: own species only.
        selective: own species always; foreign only if fitness >= 0.7.
        The harmful flag is deliberately not consulted.
        """
        if self.policy == "open":
            return True
        if grain.origin == self.species:
            return True
        if self.policy == "strict":
            return False
        return grain.fitness >= SELECTIVE_FITNESS_THRESHOLD

    def receive(self, grain: Grain) -> str:
        """Offer a grain; return accepted|rejected|contaminated|known."""
        if grain.id in self.knowledge:
            self._grains.setdefault(grain.id, grain)
            return "known"
        if not self.accepts(grain):
            return "rejected"
        self.knowledge.add(grain.id)
        self._grains[grain.id] = grain
        if grain.harmful:
            self.contaminated = True
            return "contaminated"
        return "accepted"

    @property
    def grains(self) -> list:
        """Grain objects available for bees to pick up, sorted by id."""
        return [self._grains[gid] for gid in sorted(self._grains)]


@dataclass
class Bee:
    """An agent carrying up to ``capacity`` grains between flowers.

    A visit unloads the bee: grains the flower accepts, already knows,
    or rejects all leave the load (deposited, redundant, or groomed off),
    then the bee picks up fresh grains from the flower up to capacity.
    Capacity therefore bounds how much context moves per hop.
    """

    id: str
    capacity: int = 3
    load: list = field(default_factory=list)

    def __post_init__(self) -> None:
        _require_nonempty_str("id", self.id)
        if isinstance(self.capacity, bool) or not isinstance(self.capacity, int):
            raise ValueError("capacity must be an int")
        if self.capacity < 0:
            raise ValueError("capacity must be >= 0")
        if len(self.load) > self.capacity:
            raise ValueError("load exceeds capacity")
        ids = [g.id for g in self.load]
        if len(set(ids)) != len(ids):
            raise ValueError("load contains duplicate grain ids")

    def visit(self, flower: Flower, rng: random.Random) -> dict:
        """Deposit carried grains, then pick up new ones to capacity.

        Returns counts {picked, deposited, rejected, cross}. ``deposited``
        counts grains newly taken by the flower (including a contaminant
        that took hold); ``cross`` counts deposits whose origin species
        differs from the flower's species. Grains the flower already
        knows count as neither deposited nor rejected.
        """
        counts = {"picked": 0, "deposited": 0, "rejected": 0, "cross": 0}
        for grain in list(self.load):
            result = flower.receive(grain)
            if result in ("accepted", "contaminated"):
                counts["deposited"] += 1
                if grain.origin != flower.species:
                    counts["cross"] += 1
            elif result == "rejected":
                counts["rejected"] += 1
        self.load = []
        candidates = list(flower.grains)
        rng.shuffle(candidates)
        for grain in candidates:
            if len(self.load) >= self.capacity:
                break
            self.load.append(grain)
            counts["picked"] += 1
        return counts
