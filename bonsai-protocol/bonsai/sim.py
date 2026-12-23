"""Simulation engine for the Bonsai Protocol.

Simulation only; numbers measure the mechanism, not real systems.

Policies
--------
bonsai    Keep the service at pot size: reject low-density requests when
          over the pot (higher bar in rest season, when growth slows),
          prune lowest value-density branches (cheaply in rest, only
          emergency pruning in growth), pay wiring to improve shape,
          root-prune dependencies periodically, and repot (migrate) when
          roots bind.  Honest costs: wiring/pruning/repot overhead in
          calm conditions, rejected and pruned value under flood, a
          migration freeze + value dip on repotting.
unpruned  Accept everything, never prune.  Maintenance is superlinear
          in size; health decays as the requirement outgrows the care
          budget; incidents scale with size and poor health/shape.
rewrite   Grow unpruned until size/health crosses a threshold, then a
          big-bang rewrite: large cost, branches cut hard to the
          highest-density core, some delivered value lost, health and
          roots reset.

Accounting: ``pruning_cost`` includes all bonsai care overhead (pruning,
wiring, root pruning, repotting).  ``total_cost`` = maintenance +
pruning_cost + incident costs + rewrite costs.  ``delivered_value`` is
cumulative accepted value minus rewrite/repot value losses, so history
``value`` can dip at a rewrite or repot.
"""

from . import core
from .core import Branch, POLICIES, SCENARIOS, fresh_trace, season_of


def _clamp(x, lo, hi):
    return max(lo, min(hi, x))


def _size(branches):
    return sum(b.size for b in branches)


def run_simulation(policy, scenario, seed=42):
    """Run one policy on one scenario; return the contract result dict."""
    if policy not in POLICIES:
        raise ValueError("unknown policy: %r" % (policy,))
    if scenario not in SCENARIOS:
        raise ValueError("unknown scenario: %r" % (scenario,))
    cfg = SCENARIOS[scenario]
    trace = fresh_trace(scenario, seed)
    obs = cfg["obsolescence"]
    budget = cfg["maintenance_budget"]

    branches = trace["initial_branches"]
    health = cfg["initial_health"]
    pot = cfg["pot_size"]
    root_mass = cfg["initial_size"] * cfg["initial_root_fraction"]
    shape = 0.55 if policy == "bonsai" else 0.40
    delivered = sum(b.remaining_value(obs) for b in branches)
    rejected_value = 0.0
    pruned_value = 0.0
    pruned_count = 0
    maintenance_cost = 0.0
    pruning_cost = 0.0        # pruning + wiring + root pruning + repotting
    incident_cost = 0.0
    rewrite_cost = 0.0
    repot_count = 0
    rewrite_count = 0
    incidents = 0
    last_rewrite_tick = -core.REWRITE_COOLDOWN
    root_recovery_ticks = 0
    history = []

    def root_bound():
        return _clamp(root_mass / (pot * core.ROOT_CAPACITY_FACTOR), 0.0, 1.0)

    def cut_to(target, keep_min=5):
        """Remove lowest-density branches until size <= target.

        Returns (size_cut, branches_cut, remaining_value_cut, value_cut).
        """
        nonlocal branches
        cut_size = 0.0
        cut_count = 0
        cut_remaining = 0.0
        cut_value = 0.0
        branches.sort(key=lambda b: b.density(obs))
        while branches and _size(branches) > target and len(branches) > keep_min:
            branch = branches.pop(0)
            cut_size += branch.size
            cut_count += 1
            cut_remaining += branch.remaining_value(obs)
            cut_value += branch.value
        return cut_size, cut_count, cut_remaining, cut_value

    for tick in range(cfg["ticks"]):
        season = season_of(tick)
        tick_cost = 0.0
        tick_pruned_size = 0.0
        repotting = False

        # --- repotting: roots bind -> migrate to a slightly larger pot.
        if policy == "bonsai" and root_bound() >= core.REPOT_THRESHOLD:
            cost = core.REPOT_COST_BASE + core.REPOT_COST_PER_POT * pot
            pruning_cost += cost
            tick_cost += cost
            repot_count += 1
            repotting = True
            pot *= core.REPOT_POT_GROWTH
            root_mass *= core.REPOT_ROOT_KEEP
            delivered *= (1.0 - core.REPOT_VALUE_DIP)  # brief value dip
            health = _clamp(health - core.REPOT_HEALTH_DIP,
                            core.HEALTH_FLOOR, core.HEALTH_CEILING)

        # --- feature requests from the shared trace.
        accepted_size = 0.0
        for size, value in trace["arrivals"][tick]:
            density = value / size
            accept = True
            if repotting:
                accept = False  # migration freeze: requests turned away
            elif policy == "bonsai":
                if season == "rest" and density < core.REST_REJECT_DENSITY:
                    accept = False  # rest: growth slows, bar is higher
                elif _size(branches) > pot and density < core.REJECT_DENSITY:
                    accept = False  # over pot: low-density requests refused
            if accept:
                branches.append(Branch(size=size, value=value, age=0))
                delivered += value
                accepted_size += size
            else:
                rejected_value += value

        # --- branches age; value density obsolesces.
        for branch in branches:
            branch.age += 1

        # --- bonsai pruning + wiring.
        if policy == "bonsai":
            size_now = _size(branches)
            target = None
            if season == "rest" and size_now > pot:
                target = pot
            elif size_now > pot * core.EMERGENCY_FACTOR:
                target = pot * core.EMERGENCY_TARGET
            if target is not None:
                cut_size, cut_count, cut_remaining, _ = cut_to(target)
                rate = core.PRUNE_COST_PER_SIZE
                if season == "rest":
                    rate *= core.REST_PRUNE_COST_FACTOR
                cost = rate * cut_size
                pruning_cost += cost
                tick_cost += cost
                tick_pruned_size += cut_size
                pruned_value += cut_remaining
                pruned_count += cut_count
            if season == "growth":
                # Wiring: paid shaping toward the intended form.
                pruning_cost += core.WIRING_COST
                tick_cost += core.WIRING_COST
                shape = _clamp(shape + core.WIRING_SHAPE_GAIN, 0.0, 1.0)
            else:
                shape = _clamp(shape - core.SHAPE_DECAY, 0.0, 1.0)

            # Root pruning: cut dependency mass; small dip, then gain.
            if (tick > 0 and tick % core.ROOT_PRUNE_INTERVAL == 0
                    and root_bound() >= core.ROOT_PRUNE_MIN_BOUND):
                pruning_cost += core.ROOT_PRUNE_COST
                tick_cost += core.ROOT_PRUNE_COST
                root_mass *= core.ROOT_PRUNE_KEEP
                health = _clamp(health - core.ROOT_PRUNE_HEALTH_DIP,
                                core.HEALTH_FLOOR, core.HEALTH_CEILING)
                root_recovery_ticks = core.ROOT_PRUNE_RECOVERY_TICKS
                shape = _clamp(shape + 0.05, 0.0, 1.0)
        else:
            shape = _clamp(shape - core.SHAPE_DECAY, 0.0, 1.0)

        # --- rewrite: big-bang reset past a size/health threshold.
        size_now = _size(branches)
        if (policy == "rewrite"
                and tick - last_rewrite_tick >= core.REWRITE_COOLDOWN
                and (size_now > core.REWRITE_SIZE_THRESHOLD
                     or (health < core.REWRITE_HEALTH_THRESHOLD
                         and size_now > core.REWRITE_HEALTH_MIN_SIZE))):
            cost = (core.REWRITE_COST_BASE
                    + core.REWRITE_COST_PER_SIZE * size_now)
            rewrite_cost += cost
            tick_cost += cost
            rewrite_count += 1
            last_rewrite_tick = tick
            # Keep the highest-density core; cut the rest hard.
            branches.sort(key=lambda b: b.density(obs), reverse=True)
            kept, kept_size = [], 0.0
            for branch in branches:
                if kept_size + branch.size <= core.REWRITE_TARGET_SIZE or not kept:
                    kept.append(branch)
                    kept_size += branch.size
                else:
                    tick_pruned_size += branch.size
                    pruned_value += branch.remaining_value(obs)
                    pruned_count += 1
                    delivered -= core.REWRITE_VALUE_LOSS * branch.value
            branches = kept
            health = core.REWRITE_HEALTH
            root_mass *= core.REWRITE_ROOT_KEEP
            shape = 0.6

        # --- roots grow with size and with each accepted dependency.
        root_mass += (core.ROOT_GROWTH_PER_SIZE * _size(branches)
                      + core.ROOT_PER_ACCEPTED * accepted_size)

        # --- maintenance: superlinear in size; health follows adequacy.
        size_now = _size(branches)
        required = (core.MAINT_LINEAR * size_now
                    + core.MAINT_QUADRATIC * size_now * size_now
                    + core.MAINT_PER_BRANCH * len(branches))
        maintenance_cost += required
        tick_cost += required
        adequacy = budget / required if required > 0 else 1.0
        health += core.HEALTH_RATE * (
            min(adequacy, 1.15) - core.HEALTH_ADEQUACY_PIVOT)
        if season == "rest":
            health += (core.REST_HEALTH_RECOVERY if policy == "bonsai"
                       else core.REST_HEALTH_RECOVERY_OTHER)
        if len(branches) > 60:
            health -= 0.004 * min(2.0, (len(branches) - 60) / 60.0)
        if root_recovery_ticks > 0:
            health += core.ROOT_PRUNE_RECOVERY
            root_recovery_ticks -= 1
        health = _clamp(health, core.HEALTH_FLOOR, core.HEALTH_CEILING)

        # --- incidents scale with size and poor health/shape; the
        # uniform comes from the shared trace (identical luck).
        size_factor = min(1.5, size_now / core.INCIDENT_SIZE_SCALE)
        p_incident = core.INCIDENT_BASE + 0.10 * size_factor * (
            1.5 - health) * (1.2 - 0.7 * shape)
        if trace["incident_us"][tick] < p_incident:
            incidents += 1
            cost = core.INCIDENT_COST_BASE + core.INCIDENT_COST_PER_SIZE * size_now
            incident_cost += cost
            tick_cost += cost
            health = _clamp(health - core.INCIDENT_HEALTH_HIT,
                            core.HEALTH_FLOOR, core.HEALTH_CEILING)

        history.append({
            "tick": tick,
            "season": season,
            "size": _size(branches),
            "branches": len(branches),
            "health": health,
            "value": delivered,
            "cost": tick_cost,
            "pruned": tick_pruned_size,
            "root_bound": root_bound(),
        })

    sizes = [h["size"] for h in history]
    healths = [h["health"] for h in history]
    total_cost = maintenance_cost + pruning_cost + incident_cost + rewrite_cost
    final_size = sizes[-1] if sizes else 0.0
    return {
        "policy": policy,
        "scenario": scenario,
        "seed": seed,
        "ticks": cfg["ticks"],
        "final_size": final_size,
        "peak_size": max(sizes) if sizes else 0.0,
        "mean_size": sum(sizes) / len(sizes) if sizes else 0.0,
        "final_health": healths[-1] if healths else health,
        "min_health": min(healths) if healths else health,
        "delivered_value": delivered,
        "rejected_value": rejected_value,
        "pruned_value": pruned_value,
        "pruned_count": pruned_count,
        "maintenance_cost": maintenance_cost,
        "pruning_cost": pruning_cost,
        "repot_count": repot_count,
        "rewrite_count": rewrite_count,
        "incidents": incidents,
        "total_cost": total_cost,
        "cost_per_value": total_cost / max(delivered, 1e-9),
        "value_per_size": delivered / max(final_size, 1e-9),
        "final_branches": len(branches),
        "history": history,
    }
