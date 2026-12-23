"""Aurora Protocol core simulation (stdlib only, deterministic).

Research toy. A seeded geomagnetic-storm process produces a Kp-like index
(0-9) over discrete ticks. Radio packet success and GPS-fix availability
degrade with Kp. Two imperfect signals are exposed to policies:

- aurora visibility: lagging (3 ticks), noisy, multiplied down by cloud cover
- forecast: Kp ~10 ticks ahead, noisy, can false-alarm

Policies decide each tick whether to run full-rate or in a degraded mode
(lower rate, FEC/redundancy, bulk deferral / store-and-forward, priority
traffic first). All policies in a benchmark cell see the *identical* seeded
storm + demand trace (verified by a trace digest); only their decisions and
the resulting transmissions differ.

Coupling constants are invented for the toy; this is not space-weather
forecasting (that is NOAA/SWPC territory).
"""
from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass, field

TICKS = 240
AURORA_LAG = 3
FORECAST_LEAD = 10
PACKET_BYTES = 1200
MAX_ATTEMPTS = 6          # a packet is dropped after this many attempts
FULL_CAPACITY = 6         # transmission attempts per tick, full rate
DEGRADED_CAPACITY = 3     # lower rate in degraded mode
REDUNDANCY = 2            # FEC copies per attempt in degraded mode (bytes x2)

SCENARIOS = ("quiet", "moderate_storm", "severe_storm",
             "false_alarm", "back_to_back", "cloudy")
POLICIES = ("naive", "aurora_aware", "oracle", "aurora_only")

# scenario -> (storm peaks [(centre, width, peak_kp)], cloud_cover 0..1,
#              forecast_bias: added to forecast only)
_SCENARIO_DEFS = {
    "quiet":          ([], 0.1, 0.0),
    "moderate_storm": ([(120, 45, 6.0)], 0.2, 0.0),
    "severe_storm":   ([(120, 55, 8.5)], 0.2, 0.0),
    "false_alarm":    ([], 0.1, 5.0),   # forecast screams, sky stays quiet
    "back_to_back":   ([(70, 35, 7.0), (170, 35, 7.5)], 0.2, 0.0),
    "cloudy":         ([(120, 55, 8.0)], 0.95, 0.0),  # aurora hidden
}


def regime(kp: float, prev_kp: float) -> str:
    """quiet / building / storm / recovery from Kp level and slope."""
    if kp >= 5.0:
        return "storm"
    if kp >= 3.0:
        return "building" if kp >= prev_kp else "recovery"
    return "quiet"


def radio_success_prob(kp: float) -> float:
    """Per-attempt radio packet success, degrading with Kp."""
    return max(0.05, min(0.99, 0.99 - 0.11 * kp))


def gps_availability_prob(kp: float) -> float:
    """Probability a GPS fix is available this tick, degrading with Kp."""
    return max(0.02, min(0.99, 0.99 - 0.12 * kp))


def _gauss(t: int, centre: float, width: float, peak: float) -> float:
    return peak * pow(2.718281828, -((t - centre) ** 2) / (2 * width ** 2))


@dataclass
class Trace:
    """One seeded storm + demand trace, shared identically across policies."""
    scenario: str
    seed: int
    kp: list = field(default_factory=list)          # true Kp per tick
    regimes: list = field(default_factory=list)
    aurora: list = field(default_factory=list)      # visibility 0..1 (lagging)
    forecast: list = field(default_factory=list)    # forecast Kp (lead)
    cloud: float = 0.0
    demand: list = field(default_factory=list)      # per tick: (n_priority, n_bulk)
    gps_fix: list = field(default_factory=list)     # bool per tick

    @property
    def digest(self) -> str:
        payload = json.dumps({
            "kp": [round(k, 4) for k in self.kp],
            "demand": self.demand,
            "gps": self.gps_fix,
        }, sort_keys=True)
        return hashlib.sha256(payload.encode()).hexdigest()[:16]


def make_trace(scenario: str, seed: int, ticks: int = TICKS) -> Trace:
    if scenario not in _SCENARIO_DEFS:
        raise ValueError(f"unknown scenario {scenario!r}; choose from {SCENARIOS}")
    peaks, cloud, fc_bias = _SCENARIO_DEFS[scenario]
    rng = random.Random(f"aurora:{scenario}:{seed}")
    tr = Trace(scenario=scenario, seed=seed, cloud=cloud)
    for t in range(ticks):
        base = 1.2 + sum(_gauss(t, c, w, p) for c, w, p in peaks)
        kp = max(0.0, min(9.0, base + rng.gauss(0, 0.35)))
        tr.kp.append(kp)
        tr.regimes.append(regime(kp, tr.kp[t - 1] if t else kp))
        # demand: steady priority + bulk load, identical for every policy
        tr.demand.append((rng.choice((1, 1, 2)), rng.choice((2, 3, 3, 4))))
        tr.gps_fix.append(rng.random() < gps_availability_prob(kp))
    for t in range(ticks):
        # aurora: lagging, noisy, cloud-obscured view of Kp
        lagged = tr.kp[max(0, t - AURORA_LAG)]
        vis = max(0.0, (lagged - 2.0) / 7.0) + rng.gauss(0, 0.05)
        tr.aurora.append(max(0.0, min(1.0, vis * (1.0 - cloud))))
        # forecast: noisy view of Kp FORECAST_LEAD ticks ahead (+ bias)
        ahead = tr.kp[min(ticks - 1, t + FORECAST_LEAD)]
        fc = ahead + fc_bias * _gauss(t, ticks // 2, 50, 1.0) + rng.gauss(0, 0.6)
        tr.forecast.append(max(0.0, min(9.0, fc)))
    return tr


def _degraded(policy: str, tr: Trace, t: int) -> bool:
    if policy == "naive":
        return False
    if policy == "oracle":       # perfect knowledge: labelled upper bound
        return tr.kp[t] >= 4.5
    if policy == "aurora_only":  # ablation: visible signal only, no forecast
        return tr.aurora[t] >= 0.35
    if policy == "aurora_aware":
        return tr.forecast[t] >= 4.5 or tr.aurora[t] >= 0.35
    raise ValueError(f"unknown policy {policy!r}; choose from {POLICIES}")


@dataclass
class _Packet:
    priority: bool
    born: int
    attempts: int = 0


def simulate(policy: str, trace: Trace) -> dict:
    """Run one policy over a trace. Link randomness is seeded from the trace
    identity only, so every policy draws from the same stream position-wise
    as far as its own attempt sequence goes."""
    if policy not in POLICIES:
        raise ValueError(f"unknown policy {policy!r}; choose from {POLICIES}")
    rng = random.Random(f"link:{trace.scenario}:{trace.seed}")
    queue: list[_Packet] = []
    generated = delivered = prio_gen = prio_del = 0
    attempts = retransmissions = bytes_sent = 0
    latency_sum = degraded_ticks = false_degrades = 0

    for t in range(len(trace.kp)):
        n_prio, n_bulk = trace.demand[t]
        queue += [_Packet(True, t) for _ in range(n_prio)]
        queue += [_Packet(False, t) for _ in range(n_bulk)]
        generated += n_prio + n_bulk
        prio_gen += n_prio

        degraded = _degraded(policy, trace, t)
        if degraded:
            degraded_ticks += 1
            if trace.kp[t] < 4.0:
                false_degrades += 1
        capacity = DEGRADED_CAPACITY if degraded else FULL_CAPACITY
        p = radio_success_prob(trace.kp[t])
        if degraded:  # FEC/redundancy: two chances, double bytes
            p = 1.0 - (1.0 - p) ** REDUNDANCY

        # Order: degraded mode serves priority first and defers bulk while
        # any priority packet waits (store-and-forward); naive is FIFO.
        if degraded:
            ordered = sorted(queue, key=lambda pk: (not pk.priority, pk.born))
        else:
            ordered = list(queue)
        sent, still_waiting = [], []
        for pk in ordered:
            if len(sent) < capacity and not (
                    degraded and not pk.priority
                    and any(q.priority for q in ordered)):
                sent.append(pk)
            else:
                still_waiting.append(pk)
        queue = still_waiting
        for pk in sent:
            pk.attempts += 1
            attempts += 1
            if pk.attempts > 1:
                retransmissions += 1
            bytes_sent += PACKET_BYTES * (REDUNDANCY if degraded else 1)
            if rng.random() < p:
                delivered += 1
                latency_sum += t - pk.born
                if pk.priority:
                    prio_del += 1
            elif pk.attempts < MAX_ATTEMPTS:
                queue.append(pk)   # retry later; else dropped (accounted below)
    dropped = generated - delivered - len(queue)
    return {
        "policy": policy,
        "scenario": trace.scenario,
        "seed": trace.seed,
        "trace_digest": trace.digest,
        "delivery_rate": delivered / generated if generated else 0.0,
        "priority_delivery": prio_del / prio_gen if prio_gen else 0.0,
        "mean_latency": latency_sum / delivered if delivered else 0.0,
        "bytes_sent": bytes_sent,
        "retransmissions": retransmissions,
        "gps_availability": (sum(trace.gps_fix) / len(trace.gps_fix)
                             if trace.gps_fix else 0.0),
        "degraded_ticks": degraded_ticks,
        "false_degrades": false_degrades,
        # explicit accounting: generated == delivered + dropped + queued
        "generated": generated,
        "delivered": delivered,
        "dropped": dropped,
        "queued_at_end": len(queue),
        "attempts": attempts,
    }


METRIC_KEYS = ("delivery_rate", "priority_delivery", "mean_latency",
               "bytes_sent", "retransmissions", "gps_availability",
               "degraded_ticks", "false_degrades")


def run_benchmark(seeds=(1, 2, 3), scenarios=SCENARIOS,
                  policies=POLICIES) -> dict:
    """Deterministic benchmark. Every policy in a (scenario, seed) cell runs
    on the identical trace; the cell records that trace's digest once."""
    cells = []
    for scenario in scenarios:
        for seed in seeds:
            trace = make_trace(scenario, seed)
            cells.append({
                "scenario": scenario,
                "seed": seed,
                "trace_digest": trace.digest,
                "results": {pol: simulate(pol, trace) for pol in policies},
            })
    # per (scenario, policy) means over seeds, for headline comparison
    summary = {}
    for scenario in scenarios:
        summary[scenario] = {}
        for pol in policies:
            rows = [c["results"][pol] for c in cells
                    if c["scenario"] == scenario]
            summary[scenario][pol] = {
                k: sum(r[k] for r in rows) / len(rows) for k in METRIC_KEYS
            }
    return {"ticks": TICKS, "seeds": list(seeds),
            "scenarios": list(scenarios), "policies": list(policies),
            "cells": cells, "summary": summary}
