"""Mirage Protocol core simulation.

RESEARCH TOY -- NOT A SECURITY PRODUCT.  This simulates the *claimed*
properties of decoy / plausible-deniability communication (decoy
volumes, duress keys, traffic mirages) and, mostly, why they largely
fail in practice: decoy believability decays without constant
maintenance, forensic analysis finds behavioural mismatch, and network
metadata leaks regardless of what the container holds.  Nothing here
protects anyone, and nothing here is guidance for evading anything.

Model summary
-------------
Identical seeded demand (real messages per tick) is replayed under
three policies:

* ``plain``           -- plain end-to-end baseline: no decoy, no cover.
* ``deniable``        -- decoy volume alongside the real one.
* ``deniable_mirage`` -- decoy volume plus constant-rate cover traffic
                         ("traffic mirages").

under five scenarios: ``casual``, ``coercion`` (duress-key disclosure
demanded), ``forensic`` (device imaged, decoy analysed), ``long_term``
(months of use; maintenance fatigue sets in), and ``metadata_rich``
(network observer with rich metadata).

Honest trade-offs baked into the model, not hidden:

* Cover traffic is constant-rate, so its overhead is worst exactly
  when real demand is low; it reduces metadata leak but never to zero
  (timing/volume regularities remain).
* A decoy volume does nothing for network metadata on its own.
* Believability decays every tick the decoy is not actively
  maintained, and maintenance probability collapses over a long-term
  run (fatigue), so long-term believability ends far below short-term.
* Forensic scrutiny detects a stale / behaviourally mismatched decoy
  much more often than a coercion encounter does.
* Plain wins on overhead and usability everywhere; deniability only
  helps in the coercion/forensic exposure metric, and only while the
  decoy stays believable.

``detection_probability`` means: probability the adversary identifies
or exposes the *real* communication (for plain under coercion/forensic
scrutiny that is near-certain, because there is nothing else to show;
for deniable policies it is the probability the decoy is seen through,
driven by believability, behavioural mismatch, and metadata).

Deterministic per seed.  Standard library only.
"""

from __future__ import annotations

import hashlib
import math
import random

__all__ = ["POLICIES", "SCENARIOS", "run_simulation", "run_trace"]

POLICIES = ("plain", "deniable", "deniable_mirage")
SCENARIOS = ("casual", "coercion", "forensic", "long_term", "metadata_rich")

# Default run lengths (ticks ~ days of use) when ticks is not given.
_DEFAULT_TICKS = {
    "casual": 60,
    "coercion": 60,
    "forensic": 90,
    "long_term": 365,
    "metadata_rich": 90,
}

# Per-scenario parameters.
#   scrutiny:      how hard an adversary looks (0..1)
#   decay:         believability decay per unmaintained tick
#   maintain_p:    probability the user maintains the decoy on a tick
#   fatigue:       per-tick multiplicative decay of maintain_p
#   metadata_base: how much metadata an observer can collect (0..1)
#   presents:      whether the decoy is actually presented/analysed
_SCENARIO = {
    "casual": dict(scrutiny=0.05, decay=0.004, maintain_p=0.35,
                   fatigue=1.0, metadata_base=0.35, presents=False),
    "coercion": dict(scrutiny=0.55, decay=0.006, maintain_p=0.45,
                     fatigue=1.0, metadata_base=0.55, presents=True),
    "forensic": dict(scrutiny=0.90, decay=0.006, maintain_p=0.40,
                     fatigue=1.0, metadata_base=0.70, presents=True),
    "long_term": dict(scrutiny=0.50, decay=0.012, maintain_p=0.42,
                      fatigue=0.992, metadata_base=0.60, presents=False),
    "metadata_rich": dict(scrutiny=0.65, decay=0.005, maintain_p=0.35,
                          fatigue=1.0, metadata_base=0.95, presents=False),
}

_HEADER_BYTES = 64        # per real message, all policies
_DECOY_RATIO = 0.6        # decoy traffic as a fraction of real traffic
_CONTAINER_PAD = 0.25     # fixed-size container padding overhead fraction
_COVER_BYTES_PER_TICK = 1800  # constant-rate cover traffic (mirage only)
_BELIEVABILITY_START = 0.92
_BELIEVABILITY_CAP = 0.95


def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def _validate(policy, scenario, seed, ticks):
    if policy not in POLICIES:
        raise ValueError(f"unknown policy {policy!r}; expected one of {POLICIES}")
    if scenario not in SCENARIOS:
        raise ValueError(
            f"unknown scenario {scenario!r}; expected one of {SCENARIOS}")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise TypeError("seed must be an int")
    if ticks is None:
        ticks = _DEFAULT_TICKS[scenario]
    if isinstance(ticks, bool) or not isinstance(ticks, int):
        raise TypeError("ticks must be an int")
    if ticks <= 0:
        raise ValueError("ticks must be positive")
    return ticks


def _demand(seed: int, ticks: int):
    """Seeded real demand, identical across policies and scenarios.

    Returns a list of (messages, real_bytes) per tick plus a
    fingerprint so callers can verify the demand really was identical.
    """
    rng = random.Random(seed)
    demand = []
    for _ in range(ticks):
        messages = rng.choice((0, 1, 1, 2, 2, 3))
        real_bytes = sum(rng.randint(120, 900) for _ in range(messages))
        demand.append((messages, real_bytes))
    fingerprint = hashlib.sha256(
        repr(demand).encode()).hexdigest()[:16]
    return demand, fingerprint


def _detection(policy, scenario, believability_final, believability_min,
               mismatch, metadata_leak):
    """Analytic exposure probability (see module docstring)."""
    p = _SCENARIO[scenario]
    scrutiny = p["scrutiny"]
    if policy == "plain":
        # Nothing to present: under scrutiny the real communication is
        # simply there.  Casual use has almost no adversary to detect it.
        return _clamp(0.02 + scrutiny * 0.97)
    effective = 0.6 * believability_final + 0.4 * believability_min
    base = scrutiny * (0.20 + 0.80 * (1.0 - effective))
    # Behavioural mismatch and metadata are independent tells; forensic
    # and metadata-rich adversaries weight them most.
    tell_weight = {"casual": 0.05, "coercion": 0.10, "forensic": 0.30,
                   "long_term": 0.18, "metadata_rich": 0.35}[scenario]
    tells = tell_weight * (0.55 * mismatch + 0.45 * metadata_leak)
    return _clamp(base + tells)


def _simulate(policy, scenario, seed, ticks):
    ticks = _validate(policy, scenario, seed, ticks)
    params = _SCENARIO[scenario]
    demand, fingerprint = _demand(seed, ticks)
    has_decoy = policy != "plain"
    has_cover = policy == "deniable_mirage"

    # Maintenance uniforms come from a stream independent of policy, so
    # deniable and deniable_mirage face identical upkeep behaviour:
    # cover traffic does not maintain the decoy's contents.
    upkeep_rng = random.Random(seed ^ 0x5EED)
    upkeep = [upkeep_rng.random() for _ in range(ticks)]

    believability = _BELIEVABILITY_START if has_decoy else 0.0
    believability_min = believability
    stale = 0
    stale_max = 0
    maintenance_cost = 0
    mismatch_ticks = 0.0
    real_messages = 0
    real_bytes_total = 0
    decoy_bytes_total = 0
    cover_bytes_total = 0
    plain_bytes_total = 0
    total_bytes = 0
    trace = []

    for tick in range(ticks):
        messages, real_bytes = demand[tick]
        plain_bytes = real_bytes + messages * _HEADER_BYTES
        decoy_bytes = 0
        cover_bytes = 0
        maintained = False

        if has_decoy:
            maintain_p = params["maintain_p"] * (params["fatigue"] ** tick)
            maintained = upkeep[tick] < maintain_p
            # Decoy traffic mirrors a fraction of real traffic, plus a
            # small baseline so the decoy volume is never empty.
            decoy_bytes = int(round(real_bytes * _DECOY_RATIO)) + 96
            if maintained:
                maintenance_cost += 1
                believability += (_BELIEVABILITY_CAP - believability) * 0.35
                stale = 0
            else:
                # Decay, worsened when the real side is busy while the
                # decoy sits idle: that asymmetry is the mismatch tell.
                activity = min(1.0, messages / 3.0)
                believability *= 1.0 - params["decay"] - 0.010 * activity
                stale += 1
                stale_max = max(stale_max, stale)
                mismatch_ticks += activity
            believability = _clamp(believability)
            believability_min = min(believability_min, believability)
        if has_cover:
            cover_bytes = _COVER_BYTES_PER_TICK

        tick_total = plain_bytes + decoy_bytes + cover_bytes
        if has_decoy:
            tick_total = int(round(tick_total * (1.0 + _CONTAINER_PAD)))

        real_messages += messages
        real_bytes_total += real_bytes
        decoy_bytes_total += decoy_bytes
        cover_bytes_total += cover_bytes
        plain_bytes_total += plain_bytes
        total_bytes += tick_total

        # Running metadata leak: observer sees timing/volume; cover
        # traffic dilutes the real signal but constant-rate cover has
        # its own regularity, so the leak floors well above zero.
        signal = plain_bytes_total
        observed = signal + decoy_bytes_total + cover_bytes_total
        dilution = signal / observed if observed else 1.0
        leak = _clamp(params["metadata_base"] * (0.35 + 0.65 * dilution))
        mismatch_so_far = mismatch_ticks / (tick + 1) if has_decoy else 0.0

        trace.append({
            "tick": tick,
            "real_messages": messages,
            "real_bytes": real_bytes,
            "decoy_bytes": decoy_bytes,
            "cover_bytes": cover_bytes,
            "total_bytes": tick_total,
            "cumulative_bytes": total_bytes,
            "maintained": maintained,
            "stale_ticks": stale if has_decoy else 0,
            "believability": round(believability, 6),
            "metadata_leak": round(leak, 6),
            "detection_probability": round(_detection(
                policy, scenario, believability, believability_min,
                mismatch_so_far, leak), 6),
        })

    mismatch = _clamp(mismatch_ticks / ticks) if has_decoy else 0.0
    signal = plain_bytes_total
    observed = signal + decoy_bytes_total + cover_bytes_total
    dilution = signal / observed if observed else 1.0
    metadata_leak = _clamp(params["metadata_base"] * (0.35 + 0.65 * dilution))
    detection = _detection(policy, scenario, believability,
                           believability_min, mismatch, metadata_leak)
    decoy_presented = bool(has_decoy and params["presents"])

    # Usability cost (0..1): plain is nearly free; decoy upkeep is a
    # standing burden; cover traffic adds battery/bandwidth/attention.
    if policy == "plain":
        usability = 0.05
    elif policy == "deniable":
        usability = 0.40 + 0.25 * (maintenance_cost / ticks)
    else:
        usability = 0.58 + 0.25 * (maintenance_cost / ticks)
    if scenario == "long_term" and has_decoy:
        usability += 0.10  # months of upkeep wear the user down
    usability = _clamp(usability)

    summary = {
        "policy": policy,
        "scenario": scenario,
        "seed": seed,
        "ticks": ticks,
        "demand_fingerprint": fingerprint,
        # Contract metrics.
        "overhead_ratio": round(
            total_bytes / plain_bytes_total if plain_bytes_total else 1.0, 6),
        "decoy_believability": round(believability, 6),
        "decoy_believability_final": round(believability, 6),
        "decoy_believability_min": round(believability_min, 6),
        "detection_probability": round(detection, 6),
        "metadata_leak": round(metadata_leak, 6),
        "maintenance_cost": maintenance_cost,
        "maintenance_actions": maintenance_cost,
        "usability_cost": round(usability, 6),
        "real_delivered": real_messages,
        "decoy_presented": decoy_presented,
        "decoy_presentations": 1 if decoy_presented else 0,
        # Supporting detail for bench/demo.
        "real_messages": real_messages,
        "delivery_ratio": 1.0,
        "real_bytes": real_bytes_total,
        "decoy_bytes": decoy_bytes_total,
        "cover_bytes": cover_bytes_total,
        "plain_bytes": plain_bytes_total,
        "total_bytes": total_bytes,
        "behavioural_mismatch": round(mismatch, 6),
        "stale_ticks_final": stale if has_decoy else 0,
        "stale_ticks_max": stale_max if has_decoy else 0,
        "maintenance_per_tick": round(maintenance_cost / ticks, 6),
    }
    return summary, trace


def run_simulation(policy: str, scenario: str, seed: int = 42,
                   ticks: int | None = None) -> dict:
    """Run one policy/scenario pair; return JSON-serialisable metrics.

    Demand is seeded identically across policies (verify via
    ``demand_fingerprint`` / ``real_messages``).  ``ticks=None`` uses a
    scenario default (long_term is a year of ticks; the rest are
    60--90).  RESEARCH TOY: these numbers describe the model, not any
    real system's safety.
    """
    summary, _ = _simulate(policy, scenario, seed, ticks)
    return summary


def run_trace(policy: str, scenario: str, seed: int = 42,
              ticks: int | None = None) -> dict:
    """Like :func:`run_simulation`, plus a per-tick series for the demo.

    Returns ``{"summary": ..., "trace": [...]}`` where ``summary`` is
    exactly what :func:`run_simulation` returns for the same inputs.
    """
    summary, trace = _simulate(policy, scenario, seed, ticks)
    return {
        "policy": policy,
        "scenario": scenario,
        "seed": seed,
        "ticks": summary["ticks"],
        "summary": summary,
        "trace": trace,
    }
