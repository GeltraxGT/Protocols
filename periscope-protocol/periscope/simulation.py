"""Seeded periscope-observation simulation.  Python stdlib only.

Model
-----
The world is a ring of ``SECTORS`` bearings (30 degrees each) around an
obstacle.  Targets spawn, wander between adjacent sectors, and expire.
Watchers scan one sector per tick looking for a raised mast.  Some sectors
are obstructed: a direct sensor cannot see into them at all, while a raised
periscope/mirror sees over the obstacle into whichever narrow cone it is
pointed at.

Identical seeded demand
-----------------------
The whole world -- obstructed sectors, every target's spawn tick, lifetime
and sector trajectory, every watcher's scanned sector and spotting roll --
is generated up front from ``(scenario, seed, ticks)`` alone, before any
policy runs.  Policies therefore face byte-identical demand; only their
raise/sweep/exposure decisions differ.  Separate RNG streams (derived by
string seeding, stable across Python versions) keep target demand from
shifting when watcher counts change, and vice versa.

Policies
--------
``periscope``      Scheduled cycles: raised 24 ticks sweeping a 2-sector
                   cone (3 ticks dwell per bearing step, full ring in 18),
                   lowered 12 ticks.  Sees over the obstacle.
``periscope_peek`` Short frequent peeks: raised 2 ticks with a 1-sector
                   cone, lowered 6, bearing advances one sector per peek.
                   Stealthiest, but a full ring takes 96 ticks, so many
                   targets expire unseen.  That loss is real, not tuned away.
``direct``         Exposed wide sensor: sees every unobstructed sector
                   every tick, blind into obstructed sectors, largest
                   signature.  Wins big where line-of-sight allows.
``fixed_mirror``   Always-up fixed 2-sector mirror (ablation): no sweeping,
                   permanent exposure, blind outside its cone.

Exposure / spotting
-------------------
While exposed, each watcher whose scanned sector falls inside the current
cone (for ``direct``, any unobstructed sector) spots the observer with
probability ``BASE_SPOT_P * glint * signature`` using that tick's
pre-generated roll.  Being spotted forces a 15-tick duck/shutter cooldown
with no observation and no exposure -- exposure has a consequence beyond
the counter, so always-up policies pay for it in coverage under glint or
watchful conditions.

Metrics (all JSON-serialisable)
-------------------------------
coverage            observed target-ticks / total target-ticks
detection_rate      fraction of targets observed at least once
mean/median_detection_latency_ticks
                    spawn -> first observation, over detected targets only
                    (``None`` if none detected); undetected are counted
                    separately so a policy cannot flatter latency by only
                    ever seeing easy targets without that showing.
exposure_ticks      ticks raised/exposed (cooldown ticks excluded)
spotted_count       times a watcher spotted the observer
mean_staleness_ticks
                    mean age of sector information, averaged over sectors
                    and ticks, capped at ``STALENESS_CAP`` ticks (a sector
                    never looked at would otherwise dominate unboundedly;
                    the cap is reported in the result).
freshness           1 / (1 + mean_staleness_ticks)
sweep_count         completed full-ring sweeps (0 for direct/fixed_mirror)
"""

from __future__ import annotations

import random
import statistics

SECTORS = 12
STALENESS_CAP = 120
BASE_SPOT_P = 0.005
SPOT_COOLDOWN = 15
DEFAULT_TICKS = 1200

POLICIES = ("periscope", "periscope_peek", "direct", "fixed_mirror")

# obstruction: fraction of sectors a direct sensor cannot see into.
# target_rate: expected spawns per tick.  lifetime: (min, max) ticks alive.
# move_p: probability a target steps to an adjacent sector each tick.
# glint: multiplier on spotting probability (bright conditions).
SCENARIOS = {
    "open":       {"obstruction": 1 / 12, "watchers": 2, "target_rate": 0.08,
                   "lifetime": (25, 60), "move_p": 0.05, "glint": 1.0},
    "obstructed": {"obstruction": 10 / 12, "watchers": 2, "target_rate": 0.08,
                   "lifetime": (25, 60), "move_p": 0.05, "glint": 1.0},
    "watchful":   {"obstruction": 6 / 12, "watchers": 8, "target_rate": 0.08,
                   "lifetime": (25, 60), "move_p": 0.05, "glint": 1.0},
    "busy":       {"obstruction": 6 / 12, "watchers": 3, "target_rate": 0.25,
                   "lifetime": (12, 35), "move_p": 0.18, "glint": 1.0},
    "sparse":     {"obstruction": 6 / 12, "watchers": 2, "target_rate": 0.015,
                   "lifetime": (25, 60), "move_p": 0.05, "glint": 1.0},
    "glint":      {"obstruction": 6 / 12, "watchers": 4, "target_rate": 0.08,
                   "lifetime": (25, 60), "move_p": 0.05, "glint": 4.0},
}

# signature: relative spotting-probability multiplier while exposed.
_SIGNATURE = {
    "periscope": 1.0,
    "periscope_peek": 0.7,   # brief, low mast
    "direct": 2.0,           # exposed wide sensor
    "fixed_mirror": 0.8,     # small but permanently up
}


def _rng(stream, scenario, seed):
    # String seeding is deterministic across runs and Python versions.
    return random.Random(f"periscope:{stream}:{scenario}:{seed}")


def generate_world(scenario, seed=0, ticks=DEFAULT_TICKS):
    """Pre-generate identical demand for ``(scenario, seed, ticks)``.

    Returns a dict with obstructed sectors, target trajectories
    (``targets[tick]`` = list of ``(target_id, sector)`` alive that tick),
    spawn ticks, and per-tick watcher scans/rolls.  Policy-independent.
    """
    if scenario not in SCENARIOS:
        raise ValueError(
            f"unknown scenario {scenario!r}; expected one of {sorted(SCENARIOS)}")
    if ticks <= 0:
        raise ValueError("ticks must be positive")
    cfg = SCENARIOS[scenario]

    rng_obs = _rng("obstruction", scenario, seed)
    n_blocked = round(cfg["obstruction"] * SECTORS)
    obstructed = sorted(rng_obs.sample(range(SECTORS), n_blocked))

    rng_t = _rng("targets", scenario, seed)
    targets_at = [[] for _ in range(ticks)]   # tick -> [(id, sector)]
    spawn_tick = {}
    tid = 0
    rate = cfg["target_rate"]
    whole, frac = int(rate), rate - int(rate)
    for tick in range(ticks):
        spawns = whole + (1 if rng_t.random() < frac else 0)
        for _ in range(spawns):
            sector = rng_t.randrange(SECTORS)
            lifetime = rng_t.randint(*cfg["lifetime"])
            direction = rng_t.choice((-1, 1))
            spawn_tick[tid] = tick
            for t in range(tick, min(ticks, tick + lifetime)):
                targets_at[t].append((tid, sector))
                if rng_t.random() < cfg["move_p"]:
                    sector = (sector + direction) % SECTORS
            tid += 1

    rng_w = _rng("watchers", scenario, seed)
    watcher_scans = [[rng_w.randrange(SECTORS) for _ in range(cfg["watchers"])]
                     for _ in range(ticks)]
    spot_rolls = [[rng_w.random() for _ in range(cfg["watchers"])]
                  for _ in range(ticks)]

    return {
        "scenario": scenario, "seed": seed, "ticks": ticks,
        "obstructed_sectors": obstructed,
        "targets_at": targets_at,
        "spawn_tick": spawn_tick,
        "targets_total": tid,
        "watcher_scans": watcher_scans,
        "spot_rolls": spot_rolls,
        "watchers": cfg["watchers"],
        "glint": cfg["glint"],
    }


class _PolicyState:
    """Raise/sweep schedule for one policy.  ``view(tick)`` returns
    ``(exposed, visible_sectors_or_None)`` where ``None`` means the wide
    direct view (all unobstructed sectors, resolved by the caller)."""

    def __init__(self, policy):
        self.policy = policy
        self.raises = 0
        self.sweeps = 0
        self._was_up = False
        self._bearings_seen = set()   # cone centres visited this rotation

    def _note_up(self, up, centre=None):
        if up and not self._was_up:
            self.raises += 1
        self._was_up = up
        if up and centre is not None:
            self._bearings_seen.add(centre)
            if len(self._bearings_seen) >= SECTORS:
                self.sweeps += 1
                self._bearings_seen = set()

    def view(self, tick):
        p = self.policy
        if p == "direct":
            self._note_up(True)
            return True, None
        if p == "fixed_mirror":
            self._note_up(True)
            return True, {4, 5}
        if p == "periscope":
            phase = tick % 36
            if phase >= 24:                    # lowered
                self._note_up(False)
                return False, set()
            step = phase // 3                  # 0..7, dwell 3 ticks
            centre = (step * 2) % SECTORS      # cone covers centre, centre+1
            # A rotation completes when the cone has covered every sector;
            # record both cone sectors as visited bearings.
            if self._was_up is False:
                self.raises += 1
            self._was_up = True
            self._bearings_seen.update({centre, (centre + 1) % SECTORS})
            if len(self._bearings_seen) >= SECTORS:
                self.sweeps += 1
                self._bearings_seen = set()
            return True, {centre, (centre + 1) % SECTORS}
        if p == "periscope_peek":
            phase = tick % 8
            if phase >= 2:                     # lowered between peeks
                self._note_up(False)
                return False, set()
            centre = (tick // 8) % SECTORS     # advance 1 sector per peek
            self._note_up(True, centre)
            return True, {centre}
        raise ValueError(f"unknown policy {p!r}")  # pragma: no cover


def run_simulation(policy, scenario, seed=0, ticks=DEFAULT_TICKS):
    """Run one policy against the seeded world; return a JSON-able dict."""
    if policy not in POLICIES:
        raise ValueError(
            f"unknown policy {policy!r}; expected one of {list(POLICIES)}")
    world = generate_world(scenario, seed=seed, ticks=ticks)
    obstructed = set(world["obstructed_sectors"])
    unobstructed = set(range(SECTORS)) - obstructed
    spot_p = min(1.0, BASE_SPOT_P * world["glint"] * _SIGNATURE[policy])

    state = _PolicyState(policy)
    cooldown_until = -1
    exposure_ticks = 0
    spotted = 0
    target_events = 0
    observed_events = 0
    first_seen = {}                       # target id -> tick
    sector_age = [0] * SECTORS            # ticks since sector last visible
    staleness_sum = 0.0

    for tick in range(ticks):
        alive = world["targets_at"][tick]
        target_events += len(alive)

        if tick < cooldown_until:
            exposed, visible = False, set()
            state._was_up = False
        else:
            exposed, visible = state.view(tick)
            if visible is None:           # direct wide view
                visible = unobstructed

        if exposed:
            exposure_ticks += 1
            for tid, sector in alive:
                if sector in visible:
                    observed_events += 1
                    if tid not in first_seen:
                        first_seen[tid] = tick
            # Watchers: only a watcher scanning into the cone (for direct,
            # any unobstructed sector, which is exactly `visible`) can
            # catch the mast/glint this tick.
            for scan, roll in zip(world["watcher_scans"][tick],
                                  world["spot_rolls"][tick]):
                if scan in visible and roll < spot_p:
                    spotted += 1
                    cooldown_until = tick + 1 + SPOT_COOLDOWN
                    break

        for s in range(SECTORS):
            if exposed and s in visible:
                sector_age[s] = 0
            else:
                sector_age[s] += 1
            staleness_sum += min(sector_age[s], STALENESS_CAP)

    total = world["targets_total"]
    latencies = [first_seen[tid] - world["spawn_tick"][tid]
                 for tid in first_seen]
    mean_staleness = staleness_sum / (ticks * SECTORS)

    return {
        "policy": policy,
        "scenario": scenario,
        "seed": seed,
        "ticks": ticks,
        "sectors": SECTORS,
        "obstructed_sectors": world["obstructed_sectors"],
        "watchers": world["watchers"],
        "glint_factor": world["glint"],
        "targets_total": total,
        "target_events": target_events,
        "observed_events": observed_events,
        "coverage": (observed_events / target_events) if target_events else 0.0,
        "targets_detected": len(first_seen),
        "targets_undetected": total - len(first_seen),
        "detection_rate": (len(first_seen) / total) if total else 0.0,
        "mean_detection_latency_ticks":
            (sum(latencies) / len(latencies)) if latencies else None,
        "median_detection_latency_ticks":
            float(statistics.median(latencies)) if latencies else None,
        "exposure_ticks": exposure_ticks,
        "exposure_fraction": exposure_ticks / ticks,
        "spotted_count": spotted,
        "mean_staleness_ticks": mean_staleness,
        "staleness_cap_ticks": STALENESS_CAP,
        "freshness": 1.0 / (1.0 + mean_staleness),
        "sweep_count": state.sweeps,
        "raise_count": state.raises,
    }
