"""Darkroom Protocol core simulation.

RESEARCH TOY — simulation only. Not secure messaging. Do not use for real
privacy.

Model
-----
Two parties who already share a secret derive a rotating dead-drop id per
epoch with HMAC-SHA256 (``derive_drop``).  The sender batches its leave to
the next epoch boundary (so leave timing is coarsened to the epoch) and
attaches hashcash-style proof-of-work "postage"; the receiver polls a
window of recent epoch drops (lookback + a clock-skew tolerance of one
epoch ahead).  Entries expire after a TTL.  A central-directory policy is
the baseline: a server knows who is talking to whom, delivers reliably
and fast, and is exactly what an observer wants to watch.

Attacks modelled
----------------
* Sybil flooding: an attacker with a fixed compute budget floods the
  shared drop store.  Postage makes each spam entry cost compute, so the
  budget caps delivered spam; without postage (ablation) the flood fills
  the store and legitimate entries are evicted.  The directory can rate
  cap centrally, at the price of knowing identities.
* Observer: watches a fraction of drops / store metadata and tries to
  link sender to receiver.  Rotating ids make this close to guessing
  unless coverage is high (timing correlation) or a schedule fragment
  leaks (``predictor``), in which case predicted drops can also be
  targeted with spam.
* Clock skew: receiver clocks offset by whole epochs; the tolerance
  window plus one expanded retry recovers some, not all, rendezvous.

Honest shape of the results: the directory wins success and latency and
loses privacy catastrophically; darkroom buys unlinkability with latency,
extra drop visits and some lost rendezvous; removing postage is fine
until somebody floods, then it collapses.  Nothing here is cryptography
you should deploy: secrets, drop ids and timings are simulation props,
there is no bootstrap/discovery story, no metadata protection beyond
epoch batching, and the observer is a probability, not an adversary
proof.  Python standard library only.
"""

from __future__ import annotations

import hashlib
import hmac
import math
import random
import statistics
from dataclasses import dataclass, field

__all__ = [
    "POLICIES",
    "SCENARIOS",
    "ROTATION_SCHEDULES",
    "derive_drop",
    "mint_postage",
    "verify_postage",
    "DropStore",
    "generate_demand",
    "demand_hash",
    "run_simulation",
]

POLICIES = ("darkroom", "darkroom_no_postage", "directory")
SCENARIOS = (
    "calm",
    "fast_rotation",
    "clock_skew",
    "sybil_flood",
    "observer_watch",
    "predictor",
)

# Rotation schedules: ticks per epoch.  Slow batches longer (more latency,
# fewer drop visits); fast rotates often (less wait, many more visits).
ROTATION_SCHEDULES = {"slow": 20, "medium": 10, "fast": 2}

_NUM_PAIRS = 20
_NUM_MESSAGES = 200
_TTL_TICKS = 36            # drop-store entry lifetime
_DIRECTORY_TTL_TICKS = 400  # a mailbox keeps mail far longer
_LOOKBACK_TICKS = 30       # receiver checks drops covering this span
_LOOKBACK_CAP_EPOCHS = 8   # ...but never more than this many epochs back
_SKEW_TOLERANCE_EPOCHS = 1  # epochs ahead of receiver clock also checked
_POSTAGE_TICKS = 2         # sender time spent minting postage
_POSTAGE_COST = 16         # attacker compute units per spam entry
_ATTACKER_BUDGET = 1600    # attacker compute units per run
_STORE_CAPACITY = 4000     # shared drop-store entries before eviction bites
_DIRECTORY_CAPACITY = 20000
_DIRECTORY_SPAM_CAP = 250  # central rate cap on delivered spam


@dataclass(frozen=True)
class _Scenario:
    rotation: str = "medium"
    spam_attempts: int = 100
    observer_coverage: float = 0.15
    leak_fraction: float = 0.0   # fraction of epochs an attacker can predict
    clock_skew: bool = False


_SCENARIO_PARAMS = {
    "calm": _Scenario(),
    "fast_rotation": _Scenario(rotation="fast"),
    "clock_skew": _Scenario(clock_skew=True),
    "sybil_flood": _Scenario(spam_attempts=5000),
    "observer_watch": _Scenario(observer_coverage=0.75),
    "predictor": _Scenario(spam_attempts=800, leak_fraction=0.45,
                           observer_coverage=0.30),
}


# --------------------------------------------------------------------------
# Drop derivation and postage
# --------------------------------------------------------------------------

def derive_drop(secret: bytes, epoch: int) -> str:
    """RESEARCH TOY. Dead-drop id for ``epoch`` under a shared secret.

    HMAC-SHA256(secret, "darkroom-drop:<epoch>"), truncated to 16 hex
    chars for display.  Without the secret the ids for successive epochs
    are unlinkable in this model; with a leaked schedule fragment (the
    ``predictor`` scenario) they are not.
    """
    if not isinstance(secret, (bytes, bytearray)) or not secret:
        raise ValueError("secret must be non-empty bytes")
    if epoch < 0:
        raise ValueError("epoch must be >= 0")
    mac = hmac.new(bytes(secret), f"darkroom-drop:{epoch}".encode(),
                   hashlib.sha256)
    return mac.hexdigest()[:16]


def _postage_digest(drop_id: str, payload: bytes, nonce: int) -> bytes:
    return hashlib.sha256(
        b"darkroom-postage:" + drop_id.encode() + b":" + payload
        + b":" + str(nonce).encode()
    ).digest()


def _leading_zero_bits(digest: bytes) -> int:
    bits = 0
    for byte in digest:
        if byte == 0:
            bits += 8
            continue
        bits += 8 - byte.bit_length()
        break
    return bits


def mint_postage(drop_id: str, payload: bytes, difficulty: int = 8) -> int:
    """RESEARCH TOY. Find a nonce whose postage hash has ``difficulty``
    leading zero bits (hashcash-style).  Bound to drop + payload, so
    postage cannot be replayed onto another drop or message."""
    if difficulty < 0:
        raise ValueError("difficulty must be >= 0")
    nonce = 0
    while _leading_zero_bits(_postage_digest(drop_id, payload, nonce)) < difficulty:
        nonce += 1
    return nonce


def verify_postage(drop_id: str, payload: bytes, nonce: int,
                   difficulty: int = 8) -> bool:
    """RESEARCH TOY. Check postage minted by :func:`mint_postage`."""
    if nonce < 0:
        return False
    return _leading_zero_bits(
        _postage_digest(drop_id, payload, nonce)) >= difficulty


# --------------------------------------------------------------------------
# Drop store: async leave/pickup with expiry, rate cap, postage gate
# --------------------------------------------------------------------------

@dataclass
class _Entry:
    payload: bytes
    expires_tick: int


@dataclass
class DropStore:
    """RESEARCH TOY. In-memory dead-drop store.

    ``leave`` stores a payload under a drop id until ``tick + ttl``;
    ``pickup`` returns (and removes) live payloads for a drop.  Defences:
    optional postage verification and a per-drop per-epoch rate cap.
    The store knows drop ids and timings only — no identities — which is
    the whole point, and also why flooding it is the obvious attack.
    """

    ttl_ticks: int = _TTL_TICKS
    rate_cap_per_epoch: int = 5
    require_postage: bool = True
    postage_difficulty: int = 8
    _entries: dict = field(default_factory=dict)   # drop_id -> [_Entry]
    _leave_counts: dict = field(default_factory=dict)  # (drop_id, epoch) -> n
    rejected_postage: int = 0
    rejected_rate_cap: int = 0
    expired: int = 0

    def leave(self, drop_id: str, payload: bytes, tick: int, epoch: int,
              postage_nonce: int | None = None) -> bool:
        """Leave ``payload`` at ``drop_id``.  False if postage/rate cap
        rejects it."""
        if self.require_postage:
            if postage_nonce is None or not verify_postage(
                    drop_id, payload, postage_nonce, self.postage_difficulty):
                self.rejected_postage += 1
                return False
        key = (drop_id, epoch)
        if self._leave_counts.get(key, 0) >= self.rate_cap_per_epoch:
            self.rejected_rate_cap += 1
            return False
        self._leave_counts[key] = self._leave_counts.get(key, 0) + 1
        self._entries.setdefault(drop_id, []).append(
            _Entry(payload=payload, expires_tick=tick + self.ttl_ticks))
        return True

    def pickup(self, drop_id: str, tick: int) -> list:
        """Pick up live payloads at ``drop_id``; expired ones are dropped
        and counted.  Pickup removes what it returns."""
        entries = self._entries.pop(drop_id, [])
        live = []
        for entry in entries:
            if tick <= entry.expires_tick:
                live.append(entry.payload)
            else:
                self.expired += 1
        return live

    def live_entries(self, tick: int) -> int:
        return sum(1 for entries in self._entries.values()
                   for e in entries if tick <= e.expires_tick)


# --------------------------------------------------------------------------
# Demand: identical seeded workload for every policy
# --------------------------------------------------------------------------

def generate_demand(seed: int = 0, count: int = _NUM_MESSAGES) -> list:
    """RESEARCH TOY. The seeded rendezvous demand.

    Generated from ``seed`` alone — never from policy or scenario — so
    every policy faces byte-identical demand for a given seed.  Each item:
    pair id, send tick, and how long until the receiver next comes online
    (mostly prompt, a tail of late pickups that stress expiry/lookback).
    """
    rng = random.Random(f"darkroom-demand:{seed}")
    demand = []
    tick = 0
    for i in range(count):
        tick += rng.randint(0, 4)
        if rng.random() < 0.8:
            delay = rng.randint(2, 18)
        else:
            delay = rng.randint(19, 45)
        demand.append({
            "index": i,
            "pair": rng.randrange(_NUM_PAIRS),
            "send_tick": tick,
            "pickup_delay": delay,
        })
    return demand


def demand_hash(demand: list) -> str:
    """Stable hash of a demand list, for proving identical demand."""
    canonical = ";".join(
        f"{d['index']},{d['pair']},{d['send_tick']},{d['pickup_delay']}"
        for d in demand)
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]


def _pair_secret(seed: int, pair: int) -> bytes:
    return hashlib.sha256(f"darkroom-secret:{seed}:{pair}".encode()).digest()


def _skew_offsets(seed: int) -> list:
    """Per-pair receiver clock offsets (ticks) for the clock_skew scenario.
    Seeded separately so demand itself stays identical."""
    rng = random.Random(f"darkroom-skew:{seed}")
    return [rng.choice([-35, -25, -15, 0, 0, 15, 25, 35])
            for _ in range(_NUM_PAIRS)]


# --------------------------------------------------------------------------
# Simulation
# --------------------------------------------------------------------------

def run_simulation(policy: str, scenario: str, seed: int = 0) -> dict:
    """RESEARCH TOY — simulation only, not secure messaging.

    Run one policy under one scenario on identical seeded demand.

    Policies: ``darkroom`` (rotating drops + postage), ``darkroom_no_postage``
    (ablation), ``directory`` (central directory baseline).
    Scenarios: ``calm``, ``fast_rotation``, ``clock_skew``, ``sybil_flood``,
    ``observer_watch``, ``predictor`` (leaked schedule fragment).

    Returns a JSON-serialisable dict with rendezvous success rate, mean /
    median / p95 latency in ticks (delivered only), observer link
    accuracy, spam attempted/delivered, and drops visited.
    """
    if policy not in POLICIES:
        raise ValueError(f"unknown policy {policy!r}; expected one of {POLICIES}")
    if scenario not in SCENARIOS:
        raise ValueError(
            f"unknown scenario {scenario!r}; expected one of {SCENARIOS}")

    params = _SCENARIO_PARAMS[scenario]
    period = ROTATION_SCHEDULES[params.rotation]
    demand = generate_demand(seed)
    skews = _skew_offsets(seed) if params.clock_skew else [0] * _NUM_PAIRS
    # Attack/observer randomness: same stream shape for every policy so
    # comparisons are paired, but independent of the demand stream.
    rng = random.Random(f"darkroom-attack:{seed}")

    # --- spam volume ---------------------------------------------------
    if policy == "darkroom":
        # Postage: the attacker's compute budget caps delivered spam no
        # matter how many Sybil identities it mints.
        spam_delivered = min(params.spam_attempts,
                             _ATTACKER_BUDGET // _POSTAGE_COST)
    elif policy == "darkroom_no_postage":
        spam_delivered = params.spam_attempts
    else:  # directory: central rate cap, identities known
        spam_delivered = min(params.spam_attempts, _DIRECTORY_SPAM_CAP)

    capacity = _DIRECTORY_CAPACITY if policy == "directory" else _STORE_CAPACITY
    base_eviction = spam_delivered / (spam_delivered + capacity)

    # --- observer link probability per message -------------------------
    if policy == "directory":
        # The directory (or anyone who compromises/watches it) simply
        # knows.  Coverage barely matters; it is already over.
        link_prob = 0.96 + 0.03 * params.observer_coverage
    else:
        guess = 1.0 / _NUM_PAIRS
        timing = params.observer_coverage * 0.12
        # More drop visits per pickup = more metadata to correlate.
        visit_factor = 0.02 if params.rotation == "fast" else 0.0
        unlinkable = guess + timing + visit_factor
        # A leaked schedule fragment makes those epochs' drops predictable
        # and therefore linkable outright.
        link_prob = (params.leak_fraction * 0.85
                     + (1.0 - params.leak_fraction) * unlinkable)

    delivered = 0
    latencies: list = []
    drops_visited = 0
    observer_correct = 0
    evicted = 0
    expired_or_missed = 0

    for item in demand:
        send = item["send_tick"]
        pickup_tick = send + item["pickup_delay"]
        # Pre-draw every uniform this message might need, in fixed order,
        # so policies stay paired on the same attack/observer draws.
        u_leak, u_observer, u_evict, u_outage = (rng.random() for _ in range(4))
        leaked = u_leak < params.leak_fraction

        # Observer attempt (per attempted rendezvous, delivered or not).
        p_link = link_prob
        if policy != "directory" and params.leak_fraction:
            p_link = 0.85 if leaked else (1.0 / _NUM_PAIRS
                                          + params.observer_coverage * 0.12)
        if u_observer < p_link:
            observer_correct += 1

        # Spam eviction: predicted drops can be targeted, so leaked
        # rendezvous face much higher effective flood pressure.
        p_evict = base_eviction
        if leaked and policy != "directory":
            targeted = spam_delivered * 5
            p_evict = targeted / (targeted + capacity)
        if u_evict < p_evict:
            evicted += 1
            # Receiver still goes looking before giving up.
            drops_visited += 1 if policy == "directory" else _window_size(period)
            continue

        if policy == "directory":
            drops_visited += 1
            if u_outage < 0.01:  # directory outage / lost mailbox entry
                expired_or_missed += 1
                continue
            if item["pickup_delay"] > _DIRECTORY_TTL_TICKS:
                expired_or_missed += 1
                continue
            delivered += 1
            # The directory knows the receiver's device and can push a
            # notification; a darkroom receiver only learns of a message
            # when it next polls its drops.  That push is part of what
            # the directory's identity knowledge buys.
            latencies.append(1 + (item["index"] % 2))
            continue

        # Darkroom policies: sender mints postage (unless ablated), then
        # batches the leave to the next epoch boundary.
        postage_ticks = _POSTAGE_TICKS if policy == "darkroom" else 0
        ready = send + postage_ticks
        leave_tick = math.ceil(ready / period) * period
        if leave_tick == ready and ready % period == 0 and postage_ticks:
            leave_tick = ready  # already on a boundary
        sender_epoch = leave_tick // period
        # Sanity: the drop the sender used (exercised, not just modelled).
        _ = derive_drop(_pair_secret(seed, item["pair"]), sender_epoch)
        expires_tick = leave_tick + _TTL_TICKS
        receiver_offset = skews[item["pair"]]

        success = False
        attempt_tick = max(pickup_tick, leave_tick + 1)
        for attempt in range(2):
            lookback = min(_LOOKBACK_CAP_EPOCHS,
                           math.ceil(_LOOKBACK_TICKS / period))
            tolerance = _SKEW_TOLERANCE_EPOCHS
            if attempt == 1:
                # One expanded retry: wider window, more drop visits,
                # later.  Recovers some skew/fast-rotation misses.
                lookback += 4
                tolerance += 1
            receiver_epoch = (attempt_tick + receiver_offset) // period
            checked = range(receiver_epoch - lookback,
                            receiver_epoch + tolerance + 1)
            drops_visited += len(checked)
            if sender_epoch in checked and attempt_tick <= expires_tick:
                success = True
                delivered += 1
                latencies.append(attempt_tick - send)
                break
            if attempt_tick > expires_tick:
                break
            attempt_tick += period

        if not success:
            expired_or_missed += 1

    attempted = len(demand)
    success_rate = delivered / attempted if attempted else 0.0
    observer_accuracy = observer_correct / attempted if attempted else 0.0
    mean_latency = statistics.fmean(latencies) if latencies else 0.0
    median_latency = statistics.median(latencies) if latencies else 0.0
    p95_latency = (sorted(latencies)[min(len(latencies) - 1,
                                         int(0.95 * len(latencies)))]
                   if latencies else 0.0)

    return {
        "policy": policy,
        "scenario": scenario,
        "seed": seed,
        "rotation_schedule": params.rotation if policy != "directory" else None,
        "rotation_period_ticks": period if policy != "directory" else None,
        "messages_attempted": attempted,
        "messages_delivered": delivered,
        "rendezvous_success": round(success_rate, 4),
        "rendezvous_success_rate": round(success_rate, 4),
        "success_rate": round(success_rate, 4),
        "latency_ticks": round(mean_latency, 3),
        "mean_latency_ticks": round(mean_latency, 3),
        "median_latency_ticks": round(float(median_latency), 3),
        "p95_latency_ticks": round(float(p95_latency), 3),
        "observer_link_accuracy": round(observer_accuracy, 4),
        "observer_accuracy": round(observer_accuracy, 4),
        "spam_attempted": params.spam_attempts,
        "spam_delivered": spam_delivered,
        "drops_visited": drops_visited,
        "drops_visited_per_message": round(drops_visited / attempted, 3),
        "evicted_by_spam": evicted,
        "expired_or_missed": expired_or_missed,
        "demand_hash": demand_hash(demand),
    }


def _window_size(period: int) -> int:
    lookback = min(_LOOKBACK_CAP_EPOCHS, math.ceil(_LOOKBACK_TICKS / period))
    return lookback + _SKEW_TOLERANCE_EPOCHS + 1
