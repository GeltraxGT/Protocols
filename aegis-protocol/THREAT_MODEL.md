# Aegis Protocol — Threat Model

> **RESEARCH TOY — simulation only. Not cryptography. Do not use in production.**
> Sizes/costs for X25519 / ML-KEM / ML-DSA etc. are *modelled* from public
> known figures, clearly labelled. No real post-quantum implementation is
> claimed or shipped.

This document describes threats against the *ideas* Aegis simulates, and —
more importantly — everything Aegis does not solve. Aegis itself protects
nothing: it computes no keys and encrypts no traffic. Read every "detected"
or "refused" below as "in the toy model, under its stated assumptions".

## Assets and adversaries (modelled)

Assets: the confidentiality of recorded sessions over a secrecy lifetime, the
integrity of suite negotiation, and availability of the handshake.
Adversaries considered: a network attacker who can read, drop, and modify
handshake messages; a passive recorder storing traffic for later decryption;
and non-malicious hazards — middleboxes, clock skew, buggy implementations —
which in practice break handshakes at least as often as attackers do.

## Threats

### Downgrade attacks

The attacker edits the client's offered-suite list so the peers settle on the
weakest mutual suite (in the registry, the deliberately weak
`aegis-legacy-rsa`, or classical-only where hybrid was possible).
Modelled defences: a policy floor refuses below-floor outcomes, and
transcript binding detects that the server saw a different offer than the
client sent. The benchmark ablates transcript binding to show the attack
succeeding without it — protection comes from the composition, and removing
one leg is measurable. Residual risk in any real system: floors set too low
for interop quietly re-enable the attack; detection without refusal (log and
continue) is not protection.

### Suite stripping

A narrower variant of downgrade: remove only the post-quantum or hybrid
suites, leaving a plausible classical handshake that neither peer notices.
This is the realistic shape of the attack because the result still "works".
The model's answer is the same pair — floor (`pq_required` refuses the
stripped outcome) plus transcript comparison (the offer the server received
is not the offer the client sent). Without both, stripping is silent. Any
deployment that treats hybrid as optional-by-default should assume stripping
is possible wherever negotiation is unauthenticated.

### Harvest-now-decrypt-later (HNDL)

A passive adversary records classical-only handshakes and ciphertext today
and decrypts them if/when a cryptographically relevant quantum computer
exists. No handshake-time defence detects this; the only mitigation is to
not create the exposure — use hybrid/PQ key establishment for traffic whose
secrecy lifetime might outlast the classical algorithms. Aegis models this
as arithmetic: exposed years as a function of secrecy lifetime and an
*assumed* quantum-arrival year. The model cannot tell you that year, and
hybrid labels in the model are not proofs about real algorithms.

### Implementation bugs and side channels

The most likely real-world failure. Post-quantum implementations are newer,
larger, and less battle-tested; decapsulation failures, timing leaks,
fault attacks, and plain memory bugs have historically broken sound designs.
Aegis has no implementation to attack and therefore models none of this —
which is itself the warning: a clean negotiation simulation says nothing
about whether the underlying KEM code leaks its secret through cache timing.
Constant-time discipline, fuzzing, and audit are out of scope and
non-optional in reality.

### Epoch skew

Rotating suite schedules assume peers roughly agree on the epoch. Peers on
adjacent epochs negotiate via the overlap window; peers further apart
refuse. An attacker who can skew a victim's clock/epoch view can force
refusals (denial of service) or push a peer toward an older, weaker epoch's
preferences. Aegis models skew as refusal counts, not as an authenticated
time protocol — real deployments need trustworthy time, and "refuse when
unsure" trades availability for safety every time.

### Middleboxes breaking on large ClientHellos

Hybrid/PQ key shares make the first flight much larger (modelled: a
1184 B ML-KEM-768 encapsulation key next to a 32 B X25519 share). Real
middleboxes, firewalls, and load balancers have historically choked on
unfamiliar or oversized handshake messages, causing connection failures that
look like attacks and pressure operators to disable the new suites — an
availability-driven downgrade. Aegis models bytes, not middlebox behaviour;
the honest takeaway is that handshake size is a deployability threat, not
just a bandwidth cost. See `WHY_NOT_YET.md`.

### Algorithm breakage

Any suite in the registry could fall to cryptanalysis — classical, PQ, or
the combiner concept itself. Agility (registry-driven suites, rotation,
floors that can be raised) is the mitigation, and it only works if it has
been exercised before the emergency: untested agility is a hope, not a
mechanism. Rotation in Aegis is exactly that drill. What agility cannot do
is retroactively protect recorded traffic (see HNDL) or help peers that
never update.

## What Aegis does NOT solve

- **Authentication.** No identities, certificates, or trust anchors; a
  man-in-the-middle who terminates both sides is outside the model.
- **Real confidentiality or integrity.** No keys, no AEAD, no signatures are
  computed. Transcript hashing here is tamper-evidence for toy messages,
  not a MAC.
- **Endpoint compromise, malware, key theft.** If the endpoint is owned,
  suite choice is irrelevant.
- **Traffic analysis.** Handshake sizes themselves fingerprint suites and
  epochs; padding and cover traffic are not modelled.
- **Denial of service.** Larger handshakes cost more to process and more to
  amplify; refusal-heavy floors can be turned into unavailability.
- **Side channels, faults, and implementation bugs** (above).
- **Quantum timeline prediction.** HNDL outputs are only as good as the
  assumed arrival year fed into them.
- **Interoperability.** No real stack speaks Aegis; `interop` is a policy
  flag in a simulation, not a compatibility result.
- **Governance.** Who sets floors, who can raise them, and how a fleet
  proves it rotated are organisational problems the model assumes away.

## Summary

In the model, downgrade and stripping are detected/refused only when policy
floors and transcript binding compose; HNDL is mitigated only by choosing
hybrid/PQ before recording happens; rotation buys agility at a measurable
skew-refusal cost. Everything else — authentication, implementation
security, middleboxes, endpoint trust — remains exactly as hard as it was,
and Aegis claims none of it.
