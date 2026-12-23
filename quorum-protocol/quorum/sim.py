"""Seeded simulation of quorum policies under attack / failure scenarios.

RESEARCH TOY -- do not use in production.  No real shares, keys or
approvals exist here; this is a small stochastic model whose job is to make
the *shape* of the threshold tradeoff measurable, not to predict any real
deployment.  Constants below are modelling choices, documented so the
benchmark can be argued with; they are not measurements.

Policies (k-of-n): ``single`` (1-of-1), ``quorum-2-of-3``,
``quorum-3-of-5``, ``quorum-4-of-7``.

Scenarios: ``normal``, ``device_theft``, ``lost_shares``, ``coercion``,
``members_offline``, ``collusion``.

Model (per run: 200 proposals)
------------------------------
Demand trace: generated from the seed alone -- never from the policy or
scenario -- so every policy faces the identical trace (same per-member
response delays, availability rolls, expiry windows and attacker rolls;
a policy simply uses the first ``n`` members).  Each proposal has an
expiry window of 10 +/- 1 ticks (uniform).  Gathering approvals is
sequential: latency = 1.0 base tick + the response delay of each approver
gathered, in member order, stopping at ``k``.  A member's delay is
0.5 + Exp(mean 1.0) ticks.  A proposal is *available* (succeeds) iff
``k`` distinct available members approve before the expiry window closes;
otherwise it is blocked (``blocked_rate = 1 - availability`` exactly).

Attacker shares per attempt (compromise iff attacker shares >= k; the
legitimate holders keep their copies, so attack scenarios do not shrink
the approver pool):

* ``normal`` / ``lost_shares`` / ``members_offline``: attacker gets 0
  (lost shares are assumed not found -- a stated simplification).
* ``device_theft``: 1 share copied with p=0.75, 2 shares with p=0.25
  (capped at n).  So ``single`` is compromised on every theft, 2-of-3
  only on a two-device theft, 3-of-5 and 4-of-7 never by theft alone.
* ``coercion``: 1 member coerced with p=0.45, 2 with p=0.35, 3 with
  p=0.20 (capped at n) -- coercion reaches further than theft, so even
  3-of-5 falls sometimes; 4-of-7 does not within this cap.
* ``collusion``: each member independently colludes with p=0.40, so the
  attacker holds a Binomial(n, 0.40) number of shares.  Because k/n
  exceeds 0.40 for every quorum policy, larger quorums compromise less
  often -- but never at rate zero: collusion at/above k always wins.

Approver pool:

* ``lost_shares``: each member has lost their share with p=0.30 for that
  proposal; remaining approvers are 1.25x slower (recovery checks).
* ``members_offline``: each member is offline with p=0.35; remaining
  approvers are 1.5x slower (covering for absent members).
* Other scenarios: everyone is available at normal speed.

Note the honest wrinkle this produces: under independent share loss the
small quorums can be *more* available than ``single`` (redundancy beats
the higher threshold), while 4-of-7 falls off an availability cliff --
its pool usually suffices, but sequentially gathering four slow approvals
inside the expiry window often does not.  ``single`` is fastest in every
scenario and most available whenever nobody is lost/offline, and is
compromised by any theft or coercion at all.

Metrics (all floats): ``availability`` and ``compromise_rate`` are
fractions of the 200 proposals; ``mean_latency_ticks`` averages latency
over *successful* proposals only (the mean expiry window if none
succeed); ``approvals_mean`` averages distinct approvals gathered before
execution/expiry over all proposals; ``blocked_rate = 1 - availability``.

Deterministic per seed.  ``run_benchmark`` averages each metric over the
given seeds and returns ``{scenario: {policy: metrics}}``.
"""

from __future__ import annotations

import functools
import random
from typing import Dict, Iterable, Tuple

__all__ = [
    "POLICIES",
    "SCENARIOS",
    "METRIC_NAMES",
    "PROPOSALS_PER_RUN",
    "run_simulation",
    "run_benchmark",
]

#: Policy name -> (threshold k, group size n).
POLICIES: Dict[str, Tuple[int, int]] = {
    "single": (1, 1),
    "quorum-2-of-3": (2, 3),
    "quorum-3-of-5": (3, 5),
    "quorum-4-of-7": (4, 7),
}

SCENARIOS: Tuple[str, ...] = (
    "normal",
    "device_theft",
    "lost_shares",
    "coercion",
    "members_offline",
    "collusion",
)

METRIC_NAMES: Tuple[str, ...] = (
    "availability",
    "compromise_rate",
    "mean_latency_ticks",
    "approvals_mean",
    "blocked_rate",
)

PROPOSALS_PER_RUN = 200
_MAX_MEMBERS = max(n for _k, n in POLICIES.values())

# Modelling constants -- see module docstring for rationale.
_BASE_LATENCY_TICKS = 1.0
_EXPIRY_TICKS = 10.0
_EXPIRY_JITTER_TICKS = 1.0
_DELAY_FLOOR_TICKS = 0.5
_DELAY_MEAN_TICKS = 1.0
_THEFT_TWO_SHARES_P = 0.25
_COERCION_COUNTS = (1, 2, 3)
_COERCION_WEIGHTS = (0.45, 0.35, 0.20)
_COLLUSION_P = 0.40
_LOST_P = 0.30
_LOST_DELAY_MULTIPLIER = 1.25
_OFFLINE_P = 0.35
_OFFLINE_DELAY_MULTIPLIER = 1.5


@functools.lru_cache(maxsize=None)
def _demand_trace(seed: int):
    """The identical trace every policy/scenario sees for ``seed``.

    Draws are made for the largest group (7 members) regardless of policy,
    and for every scenario's rolls regardless of scenario, so nothing in
    the trace depends on what is being measured.
    """
    rng = random.Random(seed)
    trace = []
    for _ in range(PROPOSALS_PER_RUN):
        trace.append(
            {
                "delays": [
                    _DELAY_FLOOR_TICKS + rng.expovariate(1.0 / _DELAY_MEAN_TICKS)
                    for _ in range(_MAX_MEMBERS)
                ],
                "availability_rolls": [rng.random() for _ in range(_MAX_MEMBERS)],
                "expiry": _EXPIRY_TICKS + rng.uniform(
                    -_EXPIRY_JITTER_TICKS, _EXPIRY_JITTER_TICKS
                ),
                "theft_shares": 2 if rng.random() < _THEFT_TWO_SHARES_P else 1,
                "coerced": rng.choices(_COERCION_COUNTS, _COERCION_WEIGHTS)[0],
                "colluders": [rng.random() < _COLLUSION_P for _ in range(_MAX_MEMBERS)],
            }
        )
    return trace


def _attacker_shares(scenario: str, proposal: dict, n: int) -> int:
    if scenario == "device_theft":
        return min(proposal["theft_shares"], n)
    if scenario == "coercion":
        return min(proposal["coerced"], n)
    if scenario == "collusion":
        return sum(proposal["colluders"][:n])
    return 0


def _approver_pool(scenario: str, proposal: dict, n: int):
    """(available member indices in order, delay multiplier)."""
    if scenario == "lost_shares":
        pool = [
            i for i in range(n) if proposal["availability_rolls"][i] >= _LOST_P
        ]
        return pool, _LOST_DELAY_MULTIPLIER
    if scenario == "members_offline":
        pool = [
            i for i in range(n) if proposal["availability_rolls"][i] >= _OFFLINE_P
        ]
        return pool, _OFFLINE_DELAY_MULTIPLIER
    return list(range(n)), 1.0


def run_simulation(policy: str, scenario: str, seed: int = 42) -> Dict[str, float]:
    """Run one policy under one scenario; return the five metrics.

    RESEARCH TOY -- see module docstring for the model and constants.
    Deterministic per ``seed``; identical demand trace across policies.
    """
    if policy not in POLICIES:
        raise ValueError(
            f"unknown policy {policy!r}; expected one of {sorted(POLICIES)}"
        )
    if scenario not in SCENARIOS:
        raise ValueError(
            f"unknown scenario {scenario!r}; expected one of {list(SCENARIOS)}"
        )
    k, n = POLICIES[policy]

    successes = 0
    compromises = 0
    latency_total = 0.0
    approvals_total = 0

    for proposal in _demand_trace(seed):
        if _attacker_shares(scenario, proposal, n) >= k:
            compromises += 1

        pool, multiplier = _approver_pool(scenario, proposal, n)
        latency = _BASE_LATENCY_TICKS
        gathered = 0
        for member in pool:
            if gathered >= k:
                break
            latency += proposal["delays"][member] * multiplier
            if latency > proposal["expiry"]:
                break  # this approval lands after expiry; it does not count
            gathered += 1
        approvals_total += gathered
        if gathered >= k:
            successes += 1
            latency_total += latency

    availability = successes / PROPOSALS_PER_RUN
    return {
        "availability": float(availability),
        "compromise_rate": float(compromises / PROPOSALS_PER_RUN),
        "mean_latency_ticks": float(
            latency_total / successes if successes else _EXPIRY_TICKS
        ),
        "approvals_mean": float(approvals_total / PROPOSALS_PER_RUN),
        "blocked_rate": float(1.0 - availability),
    }


def run_benchmark(
    seeds: Iterable[int] = (42, 43, 44, 45, 46),
) -> Dict[str, Dict[str, Dict[str, float]]]:
    """Average metrics over ``seeds`` for every scenario x policy.

    RESEARCH TOY -- see module docstring.  Returns
    ``{scenario: {policy: metrics}}`` with scenarios and policies in
    contract order.
    """
    seeds = tuple(seeds)
    if not seeds:
        raise ValueError("run_benchmark needs at least one seed")
    benchmark: Dict[str, Dict[str, Dict[str, float]]] = {}
    for scenario in SCENARIOS:
        benchmark[scenario] = {}
        for policy in POLICIES:
            runs = [run_simulation(policy, scenario, seed=seed) for seed in seeds]
            benchmark[scenario][policy] = {
                name: float(sum(run[name] for run in runs) / len(runs))
                for name in METRIC_NAMES
            }
    return benchmark
