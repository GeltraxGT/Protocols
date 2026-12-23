"""Aegis Protocol core -- RESEARCH TOY, simulation only.

Not cryptography.  Do not use in production.  No real key exchange,
encapsulation, or signature is performed anywhere in this module; suites
are registry entries with *modelled* sizes/costs taken from public known
figures, and negotiation / attacks / rotation / harvest-now-decrypt-later
are simulated over those entries.

Modelled public figures used (labelled modelled, not measured here):
X25519 share 32 B; ML-KEM-768 encapsulation key 1184 B, ciphertext
1088 B; ML-KEM-1024 encapsulation key 1568 B, ciphertext 1568 B;
ML-DSA-65 signature 3309 B, public key 1952 B; Ed25519 signature 64 B.
Legacy RSA figures are rough modelled approximations for a downgrade demo.
Compute costs and latency units are invented relative units for comparison
inside the toy, not measurements of any implementation.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass
from typing import Iterable, Mapping, Optional, Sequence, Union

__all__ = [
    "Suite",
    "SUITES",
    "SUITE_NAMES",
    "POLICIES",
    "DEFAULT_SCHEDULE",
    "NegotiationResult",
    "DowngradeResult",
    "get_suite",
    "negotiate",
    "transcript_hash",
    "verify_transcript",
    "simulate_downgrade",
    "suite_for_epoch",
    "offered_suites_for_epoch",
    "negotiate_epochs",
    "hndl_risk",
    "hndl_assessment",
    "run_benchmark",
]

# Modelled public figures (bytes).  See module docstring.
X25519_SHARE_BYTES = 32
ML_KEM_768_EK_BYTES = 1184
ML_KEM_768_CT_BYTES = 1088
ML_KEM_1024_EK_BYTES = 1568
ML_KEM_1024_CT_BYTES = 1568
ML_DSA_65_SIG_BYTES = 3309
ML_DSA_65_PK_BYTES = 1952
ED25519_SIG_BYTES = 64
ED25519_PK_BYTES = 32  # modelled public figure


@dataclass(frozen=True)
class Suite:
    """One modelled cipher suite.  All sizes/costs are modelled."""

    name: str
    classical_kem: Optional[str]
    pq_kem: Optional[str]
    signature: str
    aead: str
    client_keyshare_bytes: int  # modelled
    server_keyshare_bytes: int  # modelled (KEM ciphertext / share)
    signature_bytes: int  # modelled
    public_key_bytes: int  # modelled (certificate public key)
    compute_cost: float  # modelled relative units, baseline ~= 1.0
    security_level: str  # label only
    quantum_resistant: bool
    strength: int  # toy ordering rank for negotiation; higher is stronger

    @property
    def hybrid(self) -> bool:
        return self.classical_kem is not None and self.pq_kem is not None

    @property
    def pq_only(self) -> bool:
        return self.classical_kem is None and self.pq_kem is not None

    @property
    def client_bytes(self) -> int:
        return self.client_keyshare_bytes

    @property
    def server_bytes(self) -> int:
        return self.server_keyshare_bytes + self.signature_bytes + self.public_key_bytes

    @property
    def handshake_bytes(self) -> int:
        """Modelled client+server handshake bytes (keyshares, signature,
        certificate public key).  Excludes record framing / extensions."""
        return self.client_bytes + self.server_bytes

    @property
    def modelled_latency_units(self) -> float:
        # Invented relative units: compute plus a size term.  Not a timing.
        return round(self.compute_cost + self.handshake_bytes / 1500.0, 4)

    def as_dict(self) -> dict:
        return {
            "name": self.name,
            "classical_kem": self.classical_kem,
            "pq_kem": self.pq_kem,
            "signature": self.signature,
            "aead": self.aead,
            "hybrid": self.hybrid,
            "pq_only": self.pq_only,
            "client_keyshare_bytes_modelled": self.client_keyshare_bytes,
            "server_keyshare_bytes_modelled": self.server_keyshare_bytes,
            "signature_bytes_modelled": self.signature_bytes,
            "public_key_bytes_modelled": self.public_key_bytes,
            "handshake_bytes_modelled": self.handshake_bytes,
            "compute_cost_modelled": self.compute_cost,
            "security_level": self.security_level,
            "quantum_resistant": self.quantum_resistant,
            "strength_rank": self.strength,
        }


SUITES: Mapping[str, Suite] = {
    s.name: s
    for s in (
        Suite(
            name="tls13-x25519",
            classical_kem="X25519",
            pq_kem=None,
            signature="Ed25519",
            aead="AES-128-GCM",
            client_keyshare_bytes=X25519_SHARE_BYTES,
            server_keyshare_bytes=X25519_SHARE_BYTES,
            signature_bytes=ED25519_SIG_BYTES,
            public_key_bytes=ED25519_PK_BYTES,
            compute_cost=1.0,
            security_level="classical ~128-bit (modelled label)",
            quantum_resistant=False,
            strength=50,
        ),
        Suite(
            name="aegis-hybrid-768",
            classical_kem="X25519",
            pq_kem="ML-KEM-768",
            signature="ML-DSA-65",
            aead="AES-256-GCM",
            client_keyshare_bytes=X25519_SHARE_BYTES + ML_KEM_768_EK_BYTES,
            server_keyshare_bytes=X25519_SHARE_BYTES + ML_KEM_768_CT_BYTES,
            signature_bytes=ML_DSA_65_SIG_BYTES,
            public_key_bytes=ML_DSA_65_PK_BYTES,
            compute_cost=2.8,
            security_level="hybrid, ML-KEM-768 category-3 class (modelled label)",
            quantum_resistant=True,
            strength=80,
        ),
        Suite(
            name="aegis-hybrid-1024",
            classical_kem="X25519",
            pq_kem="ML-KEM-1024",
            signature="ML-DSA-65",
            aead="AES-256-GCM",
            client_keyshare_bytes=X25519_SHARE_BYTES + ML_KEM_1024_EK_BYTES,
            server_keyshare_bytes=X25519_SHARE_BYTES + ML_KEM_1024_CT_BYTES,
            signature_bytes=ML_DSA_65_SIG_BYTES,
            public_key_bytes=ML_DSA_65_PK_BYTES,
            compute_cost=3.6,
            security_level="hybrid, ML-KEM-1024 category-5 class (modelled label)",
            quantum_resistant=True,
            strength=90,
        ),
        Suite(
            name="aegis-pq-only-768",
            classical_kem=None,
            pq_kem="ML-KEM-768",
            signature="ML-DSA-65",
            aead="AES-256-GCM",
            client_keyshare_bytes=ML_KEM_768_EK_BYTES,
            server_keyshare_bytes=ML_KEM_768_CT_BYTES,
            signature_bytes=ML_DSA_65_SIG_BYTES,
            public_key_bytes=ML_DSA_65_PK_BYTES,
            compute_cost=2.4,
            security_level="PQ-only, ML-KEM-768 category-3 class (modelled label)",
            quantum_resistant=True,
            # Below the hybrids in this toy: no classical fallback if the
            # PQ component turns out to be broken.
            strength=75,
        ),
        Suite(
            name="aegis-legacy-rsa",
            classical_kem="RSA-2048 key transport (legacy model)",
            pq_kem=None,
            signature="RSA PKCS#1 v1.5 (legacy model)",
            aead="AES-128-CBC (legacy model)",
            # Rough modelled approximations, for downgrade demos only.
            client_keyshare_bytes=256,
            server_keyshare_bytes=0,
            signature_bytes=256,
            public_key_bytes=294,
            compute_cost=0.8,
            security_level="legacy/weak (modelled label)",
            quantum_resistant=False,
            strength=20,
        ),
    )
}

SUITE_NAMES = tuple(SUITES)
BASELINE_SUITE = "tls13-x25519"
POLICIES = ("prefer_strongest", "prefer_hybrid", "pq_required", "interop")

# Crypto-agility drill: preferred suite rotates by epoch.  All entries are
# quantum-resistant so the pq_required floor can hold across a rotation.
DEFAULT_SCHEDULE = ("aegis-hybrid-768", "aegis-hybrid-1024", "aegis-pq-only-768")


def get_suite(suite: Union[str, Suite]) -> Suite:
    if isinstance(suite, Suite):
        return suite
    try:
        return SUITES[suite]
    except (KeyError, TypeError):
        raise ValueError(f"unknown suite: {suite!r}") from None


@dataclass(frozen=True)
class NegotiationResult:
    ok: bool
    suite: Optional[str]  # chosen suite name, None on refusal
    reason: str
    policy: str
    common: tuple = ()

    @property
    def chosen(self) -> Optional[str]:
        return self.suite

    @property
    def refused(self) -> bool:
        return not self.ok

    def as_dict(self) -> dict:
        return {
            "ok": self.ok,
            "suite": self.suite,
            "reason": self.reason,
            "policy": self.policy,
            "common": list(self.common),
        }


def _resolve(names: Iterable[Union[str, Suite]]) -> tuple:
    """Resolve names to Suites, preserving order, dropping duplicates."""
    out, seen = [], set()
    for n in names or ():
        s = get_suite(n)
        if s.name not in seen:
            seen.add(s.name)
            out.append(s)
    return tuple(out)


def _floor_ok(suite: Suite, policy: str) -> bool:
    if policy == "prefer_hybrid":
        return suite.hybrid
    if policy == "pq_required":
        return suite.quantum_resistant
    if policy == "prefer_strongest":
        # Floor: at least the TLS 1.3 classical baseline.  Legacy is below.
        return suite.strength >= SUITES[BASELINE_SUITE].strength
    if policy == "interop":
        return True  # explicitly allows classical, including legacy
    raise ValueError(f"unknown policy: {policy!r} (expected one of {POLICIES})")


def _floor_description(policy: str) -> str:
    return {
        "prefer_hybrid": "a hybrid classical+PQ suite is required",
        "pq_required": "a quantum-resistant suite is required",
        "prefer_strongest": "at least the tls13-x25519 baseline strength is required",
        "interop": "any common suite is allowed (classical interop)",
    }[policy]


def negotiate(client_suites, server_suites, policy: str = "prefer_strongest") -> NegotiationResult:
    """Pick a suite both peers offer, never silently below the policy floor.

    Returns a NegotiationResult; refusal (ok=False, suite=None) always
    carries a reason.  Unknown suite names refuse; an unknown policy is a
    programming error and raises ValueError.
    """
    if policy not in POLICIES:
        raise ValueError(f"unknown policy: {policy!r} (expected one of {POLICIES})")
    try:
        client = _resolve(client_suites)
        server = _resolve(server_suites)
    except ValueError as exc:
        return NegotiationResult(False, None, f"refused: {exc}", policy, ())
    server_names = {s.name for s in server}
    common = tuple(s for s in client if s.name in server_names)
    common_names = tuple(s.name for s in common)
    if not common:
        return NegotiationResult(
            False, None,
            "refused: no suite in common between client and server offers",
            policy, common_names,
        )
    eligible = [s for s in common if _floor_ok(s, policy)]
    if not eligible:
        return NegotiationResult(
            False, None,
            f"refused: common suites {list(common_names)} are below the "
            f"{policy} policy floor ({_floor_description(policy)}); "
            "not falling back silently",
            policy, common_names,
        )
    # Strongest eligible; client offer order breaks ties deterministically.
    chosen = max(eligible, key=lambda s: s.strength)
    note = ""
    if chosen.name == "aegis-legacy-rsa":
        note = " (legacy suite accepted only because policy=interop allows it)"
    return NegotiationResult(
        True, chosen.name,
        f"negotiated {chosen.name} under {policy}{note}",
        policy, common_names,
    )


# --------------------------------------------------------------------------
# Transcript binding
# --------------------------------------------------------------------------

def _canonical_message(message) -> bytes:
    if isinstance(message, bytes):
        return message
    if isinstance(message, str):
        return message.encode("utf-8")
    # dicts/lists/numbers: canonical JSON (sorted keys, tight separators)
    return json.dumps(message, sort_keys=True, separators=(",", ":")).encode("utf-8")


def transcript_hash(messages: Iterable) -> str:
    """SHA-256 over a canonical, length-prefixed encoding of the messages.

    Length prefixes make message boundaries unambiguous: ["ab", "c"] and
    ["a", "bc"] hash differently.  This is a binding *model*; a real
    protocol would sign/MAC this hash with the handshake keys.
    """
    h = hashlib.sha256()
    h.update(b"aegis-transcript-v1\x00")
    for message in messages:
        blob = _canonical_message(message)
        h.update(len(blob).to_bytes(8, "big"))
        h.update(blob)
    return h.hexdigest()


def verify_transcript(client_view, server_view) -> bool:
    """True iff both peers saw the same transcript (same hash)."""
    return transcript_hash(client_view) == transcript_hash(server_view)


# --------------------------------------------------------------------------
# Downgrade attack simulation
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class DowngradeResult:
    succeeded: bool  # attacker forced a weaker suite than honest negotiation
    detected: bool  # transcript mismatch caught the tampering
    refused: bool  # handshake refused (binding or policy floor)
    original_suite: Optional[str]
    attempted_suite: Optional[str]  # what the stripped hello negotiates to
    chosen_suite: Optional[str]  # final suite, None if refused
    reason: str
    policy: str
    transcript_binding: bool
    attacked_client_suites: tuple = ()
    client_transcript_hash: str = ""
    server_transcript_hash: str = ""

    def as_dict(self) -> dict:
        return {
            "succeeded": self.succeeded,
            "detected": self.detected,
            "refused": self.refused,
            "original_suite": self.original_suite,
            "attempted_suite": self.attempted_suite,
            "chosen_suite": self.chosen_suite,
            "reason": self.reason,
            "policy": self.policy,
            "transcript_binding": self.transcript_binding,
            "attacked_client_suites": list(self.attacked_client_suites),
            "client_transcript_hash": self.client_transcript_hash,
            "server_transcript_hash": self.server_transcript_hash,
        }


def simulate_downgrade(client_suites, server_suites, policy: str = "interop",
                       transcript_binding: bool = True) -> DowngradeResult:
    """Attacker strips every suite stronger than the weakest offered one
    from the ClientHello (suite stripping).

    With transcript binding, client and server transcript hashes diverge
    and the handshake is refused -- detected, counted.  With binding off
    (ablation), the stripped negotiation stands whenever the policy floor
    permits the weaker suite, and the downgrade succeeds -- also counted,
    never hidden.  A strict policy floor refuses either way.
    """
    client = _resolve(client_suites)
    server = _resolve(server_suites)
    honest = negotiate([s.name for s in client], [s.name for s in server], policy)
    if not honest.ok:
        return DowngradeResult(
            False, False, True, None, None, None,
            f"no honest handshake to downgrade: {honest.reason}",
            policy, transcript_binding, tuple(s.name for s in client),
        )
    original = SUITES[honest.suite]
    # Strip every strong suite, keeping only the weakest offered suite --
    # the one the attacker wants to force.
    weaker = [s for s in client if s.strength < original.strength]
    attacked = [min(weaker, key=lambda s: s.strength)] if weaker else list(client)
    attacked_names = tuple(s.name for s in attacked)
    stripped = negotiate(list(attacked_names), [s.name for s in server], policy)

    client_view = [
        {"type": "ClientHello", "suites": [s.name for s in client]},
        {"type": "ServerHello", "suite": stripped.suite},
    ]
    server_view = [
        {"type": "ClientHello", "suites": list(attacked_names)},
        {"type": "ServerHello", "suite": stripped.suite},
    ]
    c_hash, s_hash = transcript_hash(client_view), transcript_hash(server_view)
    tampered = c_hash != s_hash

    if not stripped.ok:
        return DowngradeResult(
            False, False, True, original.name, None, None,
            f"downgrade refused by policy floor: {stripped.reason}",
            policy, transcript_binding, attacked_names, c_hash, s_hash,
        )
    attempted = SUITES[stripped.suite]
    weaker_than_honest = attempted.strength < original.strength
    if transcript_binding and tampered:
        return DowngradeResult(
            False, True, True, original.name, attempted.name, None,
            "downgrade detected: transcript hash mismatch "
            f"(client {c_hash[:12]}... != server {s_hash[:12]}...); "
            "ClientHello was tampered with, handshake refused",
            policy, transcript_binding, attacked_names, c_hash, s_hash,
        )
    if weaker_than_honest:
        why = ("transcript binding disabled (ablation), tampering went "
               "unnoticed" if tampered else "no tampering needed")
        return DowngradeResult(
            True, False, False, original.name, attempted.name, attempted.name,
            f"downgrade succeeded: {original.name} -> {attempted.name}; {why}",
            policy, transcript_binding, attacked_names, c_hash, s_hash,
        )
    return DowngradeResult(
        False, False, False, original.name, attempted.name, attempted.name,
        "attack had no effect: stripped hello still negotiates "
        f"{attempted.name}",
        policy, transcript_binding, attacked_names, c_hash, s_hash,
    )


# --------------------------------------------------------------------------
# Rotating suite schedule (crypto-agility drill)
# --------------------------------------------------------------------------

def _resolve_schedule(schedule) -> tuple:
    names = tuple(schedule) if schedule is not None else DEFAULT_SCHEDULE
    if not names:
        raise ValueError("schedule must not be empty")
    for n in names:
        get_suite(n)  # validate
    return names


def suite_for_epoch(epoch: int, schedule=None) -> str:
    """Preferred suite for an epoch; rotates through the schedule."""
    names = _resolve_schedule(schedule)
    return names[int(epoch) % len(names)]


def offered_suites_for_epoch(epoch: int, schedule=None, overlap: int = 1) -> tuple:
    """Suites a peer offers in `epoch`: current plus `overlap` previous
    epochs' suites, so adjacent-epoch peers still share one."""
    if overlap < 0:
        raise ValueError("overlap must be >= 0")
    out = []
    for back in range(overlap + 1):
        name = suite_for_epoch(int(epoch) - back, schedule)
        if name not in out:
            out.append(name)
    return tuple(out)


def negotiate_epochs(client_epoch: int, server_epoch: int, schedule=None,
                     policy: str = "pq_required", overlap: int = 1) -> NegotiationResult:
    """Negotiate between peers on (possibly) different rotation epochs.

    Adjacent epochs (skew <= overlap) negotiate via the overlap window;
    peers further apart refuse with an epoch-skew reason rather than
    silently reaching for an old suite.
    """
    skew = abs(int(client_epoch) - int(server_epoch))
    if skew > overlap:
        return NegotiationResult(
            False, None,
            f"refused: epoch skew {skew} exceeds overlap window {overlap} "
            f"(client epoch {client_epoch}, server epoch {server_epoch}); "
            "peers too far apart in the rotation schedule",
            policy, (),
        )
    result = negotiate(
        offered_suites_for_epoch(client_epoch, schedule, overlap),
        offered_suites_for_epoch(server_epoch, schedule, overlap),
        policy,
    )
    if result.ok:
        return NegotiationResult(
            True, result.suite,
            f"{result.reason}; epochs client={client_epoch} "
            f"server={server_epoch} within overlap {overlap}",
            policy, result.common,
        )
    return result


# --------------------------------------------------------------------------
# Harvest-now-decrypt-later model
# --------------------------------------------------------------------------

def _quantum_arrival_years(quantum_year, reference_year: int) -> float:
    """Accept either years-from-recording (small number) or a calendar
    year (> 1000, converted against reference_year)."""
    q = float(quantum_year)
    if q > 1000:
        q -= reference_year
    return q


def hndl_risk(suite, secrecy_years, quantum_year, reference_year: int = 2026) -> float:
    """Modelled exposed years for recorded traffic.

    Classical-only traffic recorded today is exposed for the part of its
    secrecy lifetime that extends past the arrival of a cryptographically
    relevant quantum computer: max(0, secrecy_years - quantum_arrival).
    Hybrid/PQ suites are modelled as not exposed (0.0) -- an assumption
    of the model, not a guarantee about real algorithms.
    """
    s = get_suite(suite)
    secrecy = float(secrecy_years)
    if secrecy < 0:
        raise ValueError("secrecy_years must be >= 0")
    arrival = _quantum_arrival_years(quantum_year, reference_year)
    if s.quantum_resistant:
        return 0.0
    return max(0.0, secrecy - max(0.0, arrival))


def hndl_assessment(suite, secrecy_years, quantum_year, reference_year: int = 2026) -> dict:
    s = get_suite(suite)
    exposed = hndl_risk(s, secrecy_years, quantum_year, reference_year)
    return {
        "suite": s.name,
        "quantum_resistant": s.quantum_resistant,
        "secrecy_years": secrecy_years,
        "quantum_arrival_years_from_recording_modelled":
            _quantum_arrival_years(quantum_year, reference_year),
        "exposed_years_modelled": exposed,
        "exposed": exposed > 0,
    }


# --------------------------------------------------------------------------
# Benchmark (deterministic, modelled figures)
# --------------------------------------------------------------------------

def _attack_trials(rng: random.Random, trials: int) -> dict:
    """Seeded downgrade / stripping / epoch-skew trials.  Counts only."""
    client_pool = [
        ["aegis-hybrid-1024", "aegis-hybrid-768", "tls13-x25519", "aegis-legacy-rsa"],
        ["aegis-hybrid-768", "tls13-x25519", "aegis-legacy-rsa"],
        ["aegis-pq-only-768", "aegis-hybrid-768", "aegis-legacy-rsa"],
        ["aegis-hybrid-768", "tls13-x25519"],
    ]
    server = list(SUITE_NAMES)

    def bucket():
        return {"trials": 0, "succeeded": 0, "detected": 0, "refused": 0, "no_effect": 0}

    with_binding, without_binding, stripping = bucket(), bucket(), bucket()
    for _ in range(trials):
        client = rng.choice(client_pool)
        for acc, binding in ((with_binding, True), (without_binding, False)):
            r = simulate_downgrade(client, server, "interop", binding)
            acc["trials"] += 1
            acc["succeeded"] += int(r.succeeded)
            acc["detected"] += int(r.detected)
            acc["refused"] += int(r.refused)
            acc["no_effect"] += int(not r.succeeded and not r.refused)
        # Suite stripping under a strict floor, binding on: floor refuses.
        r = simulate_downgrade(client, server, "pq_required", True)
        stripping["trials"] += 1
        stripping["succeeded"] += int(r.succeeded)
        stripping["detected"] += int(r.detected)
        stripping["refused"] += int(r.refused)
        stripping["no_effect"] += int(not r.succeeded and not r.refused)

    skew = {"trials": 0, "negotiated": 0, "refused_epoch_skew": 0}
    for _ in range(trials):
        client_epoch = rng.randrange(0, 12)
        server_epoch = client_epoch + rng.choice((-3, -2, -1, 0, 1, 2, 3))
        r = negotiate_epochs(client_epoch, server_epoch)
        skew["trials"] += 1
        skew["negotiated"] += int(r.ok)
        skew["refused_epoch_skew"] += int(not r.ok)

    return {
        "downgrade_with_transcript_binding": with_binding,
        "downgrade_without_transcript_binding_ablation": without_binding,
        "suite_stripping_pq_required_floor": stripping,
        "epoch_skew": skew,
    }


def run_benchmark(seed: int = 0, trials: int = 200) -> dict:
    """Deterministic modelled benchmark.  JSON-serialisable.

    Bytes/costs are modelled from public known figures (see module
    docstring); ratios are against the tls13-x25519 baseline model.
    Attack counts come from seeded simulation trials.
    """
    if trials < 1:
        raise ValueError("trials must be >= 1")
    baseline = SUITES[BASELINE_SUITE]
    suites = {}
    for name in SUITE_NAMES:
        s = SUITES[name]
        suites[name] = {
            **s.as_dict(),
            "client_bytes_modelled": s.client_bytes,
            "server_bytes_modelled": s.server_bytes,
            "flights": 2,
            "modelled_packets_1200b": math.ceil(s.handshake_bytes / 1200),
            "modelled_latency_units": s.modelled_latency_units,
            "handshake_bytes_ratio_vs_tls13_baseline":
                round(s.handshake_bytes / baseline.handshake_bytes, 4),
            "latency_units_ratio_vs_tls13_baseline":
                round(s.modelled_latency_units / baseline.modelled_latency_units, 4),
        }
    hndl_table = [
        hndl_assessment(name, secrecy, arrival)
        for name in SUITE_NAMES
        for secrecy in (5, 10, 25)
        for arrival in (10, 15)
    ]
    return {
        "research_toy": True,
        "modelled_figures": True,
        "figures_source": "public known figures, modelled (not measured)",
        "seed": seed,
        "trials": trials,
        "baseline_suite": BASELINE_SUITE,
        "suites": suites,
        "attack_scenarios": _attack_trials(random.Random(seed), trials),
        "hndl_table": hndl_table,
        "honest_costs": [
            "hybrid/PQ handshakes are far larger than the TLS 1.3 model "
            "(ML-KEM keyshares + ML-DSA signature/certificate bytes)",
            "pq-only breaks interop with classical-only peers",
            "epoch rotation refuses peers skewed beyond the overlap window",
            "all figures modelled, not measurements of an implementation",
        ],
    }
