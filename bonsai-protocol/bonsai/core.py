"""Core definitions for the Bonsai Protocol simulation.

Simulation only: numbers measure the mechanism described in CONTRACT.md,
not real trees and not real software systems.  Python stdlib only.

Design notes / constants (chosen a priori, documented, not tuned to make
bonsai win everywhere -- see sim.py for the honest-loss mechanisms):

* A *branch* is a feature: it has a size (code/complexity mass) and a
  delivered value.  Its value density ``value / size`` decays
  exponentially with age at the scenario obsolescence rate, so yesterday's
  feature becomes today's dead wood.
* The seeded feature-request trace (initial branches, per-tick arrivals,
  and per-tick incident uniforms) is generated up front from
  ``(scenario, seed)`` only -- never from the policy -- and deep-copied
  per policy.  Every policy faces identical requests and identical
  incident luck (common random numbers); only its decisions differ.
* ``maintenance budget`` is care capacity per tick.  Maintenance actually
  paid is the required amount (superlinear in size); when the requirement
  outgrows the budget, health decays -- you can pay overtime and still be
  stretched too thin.
"""

import copy
import math
import random
import zlib
from dataclasses import dataclass

POLICIES = ("bonsai", "unpruned", "rewrite")

# ---------------------------------------------------------------------------
# Scenarios.  Each defines: ticks, arrival rate (requests/tick, Poisson),
# value/size distribution means (lognormal), obsolescence rate (per tick
# exponential decay of value density), maintenance budget (care capacity
# per tick), initial size/branches, pot size (bonsai target), initial
# health and initial root mass fraction.
# ---------------------------------------------------------------------------
SCENARIOS = {
    # Calm conditions: a trickle of requests.  Bonsai overhead (wiring,
    # pruning, repotting) is expected to roughly cancel or exceed its
    # maintenance saving here -- an honest loss, by design.
    "steady_pressure": {
        "ticks": 180,
        "arrival_rate": 0.2,
        "value_mean": 10.0,
        "size_mean": 4.0,
        "obsolescence": 0.004,
        "maintenance_budget": 9.0,
        "initial_size": 40.0,
        "initial_branches": 10,
        "pot_size": 90.0,
        "initial_health": 0.90,
        "initial_root_fraction": 0.55,
    },
    # A flood of feature requests: unpruned size and superlinear
    # maintenance explode; bonsai must reject/prune real value to hold
    # the pot, and roots bind hard enough to force repotting.
    "feature_flood": {
        "ticks": 240,
        "arrival_rate": 1.7,
        "value_mean": 9.0,
        "size_mean": 4.2,
        "obsolescence": 0.006,
        "maintenance_budget": 9.0,
        "initial_size": 40.0,
        "initial_branches": 10,
        "pot_size": 90.0,
        "initial_health": 0.90,
        "initial_root_fraction": 0.55,
    },
    # Taste shifts fast: value density decays quickly, dead wood piles
    # up, and pruning by density matters more than pruning by size.
    "shifting_taste": {
        "ticks": 240,
        "arrival_rate": 0.8,
        "value_mean": 11.0,
        "size_mean": 4.0,
        "obsolescence": 0.020,
        "maintenance_budget": 9.0,
        "initial_size": 40.0,
        "initial_branches": 10,
        "pot_size": 90.0,
        "initial_health": 0.90,
        "initial_root_fraction": 0.55,
    },
    # Care capacity is scarce: even a pot-sized service is borderline,
    # anything larger decays.  Bonsai overhead still has to be paid.
    "maintenance_drought": {
        "ticks": 240,
        "arrival_rate": 0.65,
        "value_mean": 10.0,
        "size_mean": 4.0,
        "obsolescence": 0.006,
        "maintenance_budget": 2.0,
        "initial_size": 40.0,
        "initial_branches": 10,
        "pot_size": 90.0,
        "initial_health": 0.90,
        "initial_root_fraction": 0.55,
    },
    # Start already overgrown and unhealthy, roots half-bound: bonsai
    # must cut inherited dead wood (real pruned value), rewrite is
    # tempted early, unpruned starts behind and falls further.
    "legacy_debt": {
        "ticks": 240,
        "arrival_rate": 0.6,
        "value_mean": 10.0,
        "size_mean": 4.0,
        "obsolescence": 0.010,
        "maintenance_budget": 7.0,
        "initial_size": 180.0,
        "initial_branches": 45,
        "pot_size": 130.0,
        "initial_health": 0.65,
        "initial_root_fraction": 0.55,
    },
}

# ---------------------------------------------------------------------------
# Mechanism constants (see sim.py for use).
# ---------------------------------------------------------------------------
SEASON_CYCLE = 12          # ticks per season cycle
GROWTH_TICKS = 8           # first 8 ticks growth, remaining 4 rest
PRUNE_COST_PER_SIZE = 0.35         # per unit size pruned, growth season
REST_PRUNE_COST_FACTOR = 0.6       # pruning is cheaper in rest
EMERGENCY_FACTOR = 1.3     # growth-season pruning only above pot*this
EMERGENCY_TARGET = 1.1     # ...and only back down to pot*this
REJECT_DENSITY = 1.6       # over pot: reject requests below this density
REST_REJECT_DENSITY = 2.2  # in rest, growth slows: higher bar to accept
WIRING_COST = 0.45         # per growth tick, bonsai only
WIRING_SHAPE_GAIN = 0.02   # shape (0..1) gained per wired tick
SHAPE_DECAY = 0.004        # shape lost per tick unwired / per big arrival
ROOT_GROWTH_PER_SIZE = 0.010   # root mass gained per unit size per tick
ROOT_PER_ACCEPTED = 0.10       # root mass per unit accepted size
ROOT_CAPACITY_FACTOR = 1.6     # root_bound = root_mass / (pot * this)
REPOT_THRESHOLD = 0.85         # root_bound at/above which bonsai repots
REPOT_COST_BASE = 60.0
REPOT_COST_PER_POT = 0.4
REPOT_POT_GROWTH = 1.18        # new pot is slightly larger
REPOT_ROOT_KEEP = 0.35         # fraction of root mass kept after repot
REPOT_VALUE_DIP = 0.005        # fraction of delivered value lost (dip)
REPOT_HEALTH_DIP = 0.03
ROOT_PRUNE_INTERVAL = 36       # ticks between root-pruning opportunities
ROOT_PRUNE_MIN_BOUND = 0.45    # only root-prune when this bound
ROOT_PRUNE_KEEP = 0.75         # fraction of root mass kept
ROOT_PRUNE_COST = 6.0
ROOT_PRUNE_HEALTH_DIP = 0.015  # small dip now...
ROOT_PRUNE_RECOVERY = 0.005    # ...then this health gain per tick
ROOT_PRUNE_RECOVERY_TICKS = 6
MAINT_LINEAR = 0.012           # maintenance = a*size + b*size^2 + c*branches
MAINT_QUADRATIC = 0.00003      # superlinear term
MAINT_PER_BRANCH = 0.02
HEALTH_RATE = 0.025            # health response to budget adequacy
HEALTH_ADEQUACY_PIVOT = 0.9    # adequacy below this decays health
REST_HEALTH_RECOVERY = 0.006   # bonsai rest-season recovery
REST_HEALTH_RECOVERY_OTHER = 0.001
HEALTH_FLOOR = 0.05
HEALTH_CEILING = 0.98
INCIDENT_BASE = 0.02
INCIDENT_SIZE_SCALE = 300.0
INCIDENT_COST_BASE = 12.0
INCIDENT_COST_PER_SIZE = 0.04
INCIDENT_HEALTH_HIT = 0.02
REWRITE_SIZE_THRESHOLD = 320.0
REWRITE_HEALTH_THRESHOLD = 0.32
REWRITE_HEALTH_MIN_SIZE = 180.0
REWRITE_TARGET_SIZE = 70.0     # keep highest-density branches up to this
REWRITE_COST_BASE = 150.0
REWRITE_COST_PER_SIZE = 0.5    # per unit of pre-rewrite size
REWRITE_VALUE_LOSS = 0.25      # fraction of removed branches' value lost
REWRITE_HEALTH = 0.92
REWRITE_ROOT_KEEP = 0.3
REWRITE_COOLDOWN = 40          # minimum ticks between rewrites


@dataclass
class Branch:
    """One feature branch."""

    size: float
    value: float
    age: int = 0

    def density(self, obsolescence):
        """Current value density; decays as the branch obsolesces."""
        return (self.value / self.size) * math.exp(-obsolescence * self.age)

    def remaining_value(self, obsolescence):
        """Value still embodied in the branch at its current density."""
        return self.value * math.exp(-obsolescence * self.age)


def season_of(tick):
    """Season for a tick: 8 growth ticks, then 4 rest, repeating."""
    return "growth" if (tick % SEASON_CYCLE) < GROWTH_TICKS else "rest"


def _poisson(rng, rate):
    """Knuth Poisson draw; deterministic for a seeded rng."""
    limit = math.exp(-rate)
    count = 0
    product = 1.0
    while True:
        product *= rng.random()
        if product <= limit:
            return count
        count += 1


def _lognormal(rng, mean, sigma):
    return max(0.2, mean * math.exp(rng.gauss(0.0, sigma) - sigma * sigma / 2.0))


def generate_trace(scenario, seed=42):
    """Generate the identical seeded trace every policy will face.

    Returns a dict with ``initial_branches`` (list of Branch),
    ``arrivals`` (per-tick list of (size, value) requests) and
    ``incident_us`` (per-tick uniform in [0, 1) for incident checks).
    Depends only on ``(scenario, seed)``; callers deep-copy per policy.
    """
    if scenario not in SCENARIOS:
        raise ValueError("unknown scenario: %r" % (scenario,))
    cfg = SCENARIOS[scenario]
    rng = random.Random(zlib.crc32(scenario.encode("utf-8")) ^ (seed * 1000003))

    # Initial branches: sizes scaled so they sum to initial_size; ages
    # spread so some inherited branches are already dead wood.
    raw = [_lognormal(rng, cfg["size_mean"], 0.4)
           for _ in range(cfg["initial_branches"])]
    scale = cfg["initial_size"] / sum(raw)
    initial = []
    for size in raw:
        size *= scale
        value = size * (cfg["value_mean"] / cfg["size_mean"]) * math.exp(
            rng.gauss(0.0, 0.45))
        age = rng.randrange(0, 80)
        initial.append(Branch(size=size, value=value, age=age))

    arrivals = []
    incident_us = []
    for _tick in range(cfg["ticks"]):
        requests = []
        for _ in range(_poisson(rng, cfg["arrival_rate"])):
            requests.append((
                _lognormal(rng, cfg["size_mean"], 0.4),
                _lognormal(rng, cfg["value_mean"], 0.45),
            ))
        arrivals.append(requests)
        incident_us.append(rng.random())

    return {
        "initial_branches": initial,
        "arrivals": arrivals,
        "incident_us": incident_us,
    }


def fresh_trace(scenario, seed=42):
    """A deep copy of the trace, safe for one policy to mutate."""
    return copy.deepcopy(generate_trace(scenario, seed))
