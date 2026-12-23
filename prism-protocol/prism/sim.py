"""Deterministic policy/scenario simulation for Prism Protocol.

RESEARCH TOY -- do not use in production.

This is a *model*, not a measurement of any real network.  It exists
to make the trade-offs in CONTRACT.md concrete and comparable:

- ``prism``        Shamir k=3 of n=5 across 5 channels.
- ``prism_wide``   Shamir k=5 of n=9 across 9 channels.
- ``single_e2e``   one channel carrying the full ciphertext.
- ``replicated``   the full copy on each of 5 channels.

Model assumptions (all stated, none hidden): message 200 bytes,
padded to the 256-byte bucket for the secret-shared policies, so a
prism share is 256 bytes while a single/replicated copy is the
200-byte message; per-channel latency is a uniform 1..5 ticks and a
failed reconstruction costs a 10-tick timeout; lossy drops each
channel independently with p=0.25; outage takes 2 channels down for
multi-channel policies and takes the single channel down with
p=0.4; compromise scenarios let the attacker read 1 / 2 / k channels
(for single_e2e, its one channel; replicated needs only 1 copy, so
any read compromises it).  Metadata: prism shares carry rotating
pseudonyms and no recipient, so no single observer ever obtains a
complete sender+recipient+timing tuple (exposure 0); single and
replicated copies carry the full routing header (exposure 1).
Compromise of a single_e2e channel is counted as compromise_rate 1
in this model: the lone channel is the whole exposure surface --
content confidentiality then rests entirely on that one E2E layer,
with no split-spectrum redundancy behind it.
"""

import random

POLICIES = ("prism", "prism_wide", "single_e2e", "replicated")
SCENARIOS = (
    "clean",
    "lossy",
    "outage",
    "compromise_1",
    "compromise_2",
    "colluding_k",
    "metadata_observer",
)

_MESSAGE_BYTES = 200
_BUCKET_BYTES = 256
_LOSS_P = 0.25
_SINGLE_OUTAGE_P = 0.4
_TIMEOUT_TICKS = 10

# policy -> (shares_sent, shares_needed, bytes_per_share, metadata_exposure)
_POLICY_CONFIG = {
    "prism": (5, 3, _BUCKET_BYTES, 0.0),
    "prism_wide": (9, 5, _BUCKET_BYTES, 0.0),
    "single_e2e": (1, 1, _MESSAGE_BYTES, 1.0),
    "replicated": (5, 1, _MESSAGE_BYTES, 1.0),
}


def _check_int(value, name):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int, got {value!r}")
    return value


def _attacker_reads(policy, scenario, shares_needed):
    """How many channels the attacker reads in this scenario."""
    if scenario == "compromise_1":
        reads = 1
    elif scenario == "compromise_2":
        reads = 2
    elif scenario == "colluding_k":
        reads = shares_needed
    else:
        return 0
    if policy == "single_e2e":
        return 1  # its one channel
    return reads


def run_simulation(policy, scenario, trials=400, seed=42):
    """Run ``trials`` deterministic trials of ``policy`` x ``scenario``.

    Returns a dict with policy, scenario, trials,
    reconstruction_rate, compromise_rate, overhead_ratio (bytes
    sent / 200 message bytes), mean_latency_ticks,
    metadata_exposure, shares_sent and shares_needed.  The same
    seed always produces the same result.
    """
    if policy not in _POLICY_CONFIG:
        raise ValueError(f"unknown policy {policy!r}; expected one of {POLICIES}")
    if scenario not in SCENARIOS:
        raise ValueError(
            f"unknown scenario {scenario!r}; expected one of {SCENARIOS}"
        )
    _check_int(trials, "trials")
    if trials < 1:
        raise ValueError(f"trials must be >= 1, got {trials}")
    _check_int(seed, "seed")

    shares_sent, shares_needed, bytes_per_share, metadata = (
        _POLICY_CONFIG[policy]
    )
    overhead = shares_sent * bytes_per_share / _MESSAGE_BYTES

    # Content compromise is a threshold fact, not a coin flip: the
    # attacker either holds >= shares_needed channels or learns
    # nothing (for prism, information-theoretically).  It is still
    # accumulated per trial so the rate is honestly trials-based.
    compromised = (
        _attacker_reads(policy, scenario, shares_needed) >= shares_needed
        and scenario in ("compromise_1", "compromise_2", "colluding_k")
    )

    rng = random.Random(f"prism-sim:{seed}:{policy}:{scenario}")
    reconstructed = 0
    compromise_count = 0
    latency_total = 0

    for _ in range(trials):
        if compromised:
            compromise_count += 1

        # Which channels deliver, and after how many ticks.
        arrivals = []
        if scenario == "outage" and policy == "single_e2e":
            down = {0} if rng.random() < _SINGLE_OUTAGE_P else set()
        elif scenario == "outage":
            down = set(rng.sample(range(shares_sent), 2))
        else:
            down = set()
        for channel in range(shares_sent):
            latency = rng.randint(1, 5)
            if channel in down:
                continue
            if scenario == "lossy" and rng.random() < _LOSS_P:
                continue
            arrivals.append(latency)

        if len(arrivals) >= shares_needed:
            reconstructed += 1
            arrivals.sort()
            # Receiver can reconstruct when the shares_needed-th
            # fastest share lands.
            latency_total += arrivals[shares_needed - 1]
        else:
            latency_total += _TIMEOUT_TICKS

    return {
        "policy": policy,
        "scenario": scenario,
        "trials": trials,
        "reconstruction_rate": reconstructed / trials,
        "compromise_rate": compromise_count / trials,
        "overhead_ratio": overhead,
        "mean_latency_ticks": latency_total / trials,
        "metadata_exposure": metadata,
        "shares_sent": shares_sent,
        "shares_needed": shares_needed,
    }


def _epoch_sample(pool_size, n, epoch, seed):
    rng = random.Random(f"prism-rotate:{seed}:{epoch}:{pool_size}:{n}")
    return rng.sample(range(pool_size), n)


def rotate_channels(pool_size, n, epoch, seed=0):
    """Pick ``n`` distinct channels from a pool, rotating per epoch.

    Deterministic for a given (pool_size, n, epoch, seed); adjacent
    epochs pick a different set whenever the pool is larger than
    ``n`` (if pool_size == n there is only one possible set).
    """
    _check_int(pool_size, "pool_size")
    _check_int(n, "n")
    _check_int(epoch, "epoch")
    _check_int(seed, "seed")
    if pool_size < 1:
        raise ValueError(f"pool_size must be >= 1, got {pool_size}")
    if not 1 <= n <= pool_size:
        raise ValueError(f"need 1 <= n <= pool_size, got n={n}, pool={pool_size}")
    if epoch < 0:
        raise ValueError(f"epoch must be >= 0, got {epoch}")

    chosen = _epoch_sample(pool_size, n, epoch, seed)
    if epoch > 0 and n < pool_size:
        previous = _epoch_sample(pool_size, n, epoch - 1, seed)
        if set(chosen) == set(previous):
            # Astronomically unlikely, but guarantee rotation:
            # swap one channel for one outside the set.
            outside = next(c for c in range(pool_size) if c not in set(chosen))
            chosen = [outside] + chosen[1:]
    return chosen
