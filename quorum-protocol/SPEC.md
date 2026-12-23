# Quorum Protocol — Specification (Research Toy)

> **RESEARCH TOY — do not use in production.** This document describes a
> simulation and an educational model of threshold approval. It is **not**
> an IETF RFC, not a standard, not a product specification, and it makes
> **no security claim** for the toy implementation in this repository.
> There are no real threshold signatures, no real threshold decryption,
> and no real key material here. Shamir sharing over a prime field, where
> present, is implemented for education; the approval workflow is modelled,
> not authenticated. Do not protect anything real with this code, this
> design sketch, or numbers derived from them.

```
Status:        Research toy / educational simulation
Intended use:  Teaching, measurement, design discussion
Not intended:  Production messaging, custody, authorisation, identity
Standard:      None. Explicitly not IETF, not NIST, not a vendor spec.
```

## 1. Introduction

Quorum Protocol explores one idea: a message or action is valid only when
*k* of *n* members approve it (written *k*-of-*n*, with `1 <= k <= n`).
No single device or person can send, decrypt, or authorise alone when
`k > 1`. The degenerate case `k = 1` ("single") is kept as a baseline so
the cost and benefit of a quorum can be measured against the thing most
systems actually ship.

The idea is old and respectable in its real forms — threshold signatures,
threshold decryption, multisignature wallets, split-knowledge ceremonies
for root keys. This repository is not one of those real forms. It models
the *shape* of the workflow (propose, approve, reach threshold, execute or
expire) and the *shape* of the trade-off (compromise resistance versus
availability and latency), so the trade-off can be discussed with numbers
instead of slogans.

### 1.1 What this spec is for

- To define roles, flows, and state transitions precisely enough that a
  simulation, a demo, and a benchmark can agree with each other.
- To name the concepts a real system would need (distributed key
  generation, share rotation, proactive refresh, revocation) and to mark,
  for each one, whether the toy implements it, models it, or merely
  mentions it.
- To state measurement rules so benchmark results are reproducible and
  comparable across policies.
- To state honest limits in the same document as the design, not in a
  footnote someone else has to find.

### 1.2 What this spec is not for

- It is not a wire protocol. There is no message format, no transport, no
  serialisation, no versioning, and no interoperability target.
- It is not a cryptographic design. No algorithm here has been reviewed,
  and the educational Shamir implementation must not be treated as a
  vetted secret-sharing library.
- It is not evidence that threshold-everything is a good default. See
  `WHY_NOT_YET.md` for the argument that, for most products, it is not.

## 2. Terminology

The key words **MUST**, **MUST NOT**, **SHOULD**, and **MAY** in this
document describe the *model's internal consistency rules* (what the
simulation and tests enforce), not requirements on any real deployment.
Reading them as production requirements would be a category error, and
the banner at the top of this file exists to prevent exactly that.

- **Member** — one of the *n* participants who can approve. In the toy, a
  member is an identifier in a list. In a real system a member would hold
  a key share on a device, and identity, authentication, and device
  binding would be most of the actual work.
- **Share** — one piece of a split secret, or, in the workflow model, one
  member's capacity to contribute an approval. The toy conflates these
  two senses deliberately and labels where it does so; a real threshold
  signature scheme never assembles shares into a secret at all.
- **Threshold (k)** — the minimum number of distinct approvals (or shares)
  required. Approvals from the same member twice MUST NOT count twice.
- **Proposal** — a candidate action awaiting approvals, with an identity,
  a description of the action, and an expiry.
- **Quorum** — a set of at least *k* distinct members who have approved
  the same proposal before it expires.
- **Execution** — carrying out the action once a quorum exists. In the toy,
  execution is a boolean (`can_execute`); nothing real is executed.
- **Dealer** — a party who generates a secret and deals shares. The toy's
  educational Shamir path has an implicit dealer. A real system SHOULD
  avoid a dealer via distributed key generation (Section 5).
- **Epoch** — a period during which a particular set of shares is valid.
  Rotation and proactive refresh (Section 9) move the group to a new
  epoch without necessarily changing the underlying secret or public key.

## 3. Roles

| Role | Toy model | Real system would additionally need |
|---|---|---|
| Proposer | Creates a proposal | Authenticated identity, rate limits, anti-spam |
| Approver (member) | Records an approval | Key share on a device, user confirmation UX, biometric/PIN gate |
| Executor | Checks `can_execute` | Atomic execution, replay protection, audit log |
| Dealer | Implicit in toy Shamir split | Eliminated by DKG, or a heavily audited ceremony |
| Observer / auditor | Reads benchmark output | Transparency log, metadata minimisation |
| Attacker | Modelled as holding some shares | Everything in `THREAT_MODEL.md`, and more |

A member MAY also be a proposer. The model does not require the proposer
to be excluded from approving; a real deployment might, and that policy
choice changes both usability and the collusion maths. Any comparison
across policies MUST state which choice was made.

Non-members MUST NOT be able to approve. Duplicate approvals from one
member MUST be rejected (or ignored idempotently — but they MUST NOT
advance the count). These two rules are the entire authentication story
of the toy, which is to say: there is no authentication story. Approvals
are modelled, not authenticated. Anyone who can call the function can
approve as anyone. That sentence should be kept in mind through every
section that follows.

## 4. Parameters and policies

The benchmark compares four policies:

| Policy | k | n | Reading |
|---|---:|---:|---|
| `single` | 1 | 1 | One key, one approver. The baseline most systems ship. |
| `quorum-2-of-3` | 2 | 3 | Any two of three. Tolerates 1 loss, resists 1 compromise. |
| `quorum-3-of-5` | 3 | 5 | Tolerates 2 losses, resists 2 compromises. |
| `quorum-4-of-7` | 4 | 7 | Tolerates 3 losses, resists 3 compromises. |

Two numbers summarise a policy's static posture:

- **Compromise threshold:** an attacker needs *k* shares. Below *k*, in a
  real threshold scheme, they learn nothing and can forge nothing. In the
  toy, "compromise" is modelled as attacker shares `>= k` (for `single`,
  `>= 1`).
- **Loss tolerance:** the group survives losing `n - k` members. Lose one
  more and availability falls off a cliff — not a slope, a cliff — because
  the remaining members can never reach *k*. This cliff is the single
  most important qualitative fact in the whole design space, and the
  benchmark's `lost_shares` and `members_offline` scenarios exist to make
  it visible.

Raising *k* and *n* together buys compromise resistance and loss
tolerance simultaneously, at the price of latency, coordination cost, and
ceremony complexity. There is no free parameter.

## 5. Share dealing and distributed key generation (concept)

### 5.1 The toy path (dealer-based, educational)

The educational Shamir implementation splits a secret integer over a prime
field into *n* shares, any *k* of which reconstruct the secret and any
*k − 1* of which (in exact arithmetic over the field) reveal nothing
about it. Validation: `1 <= k <= n`, distinct share coordinates, secret
inside the field.

This path has a dealer: whoever runs the split knows the secret. It also
has a reconstruction moment: whoever combines *k* shares learns the
secret. Both are acceptable in a classroom and unacceptable as the
security basis of a real threshold system, because the dealer and the
reconstructor are each a single point of compromise — precisely what a
quorum is supposed to eliminate. The reconstruction path in this
repository MUST stay clearly labelled as a toy path wherever it appears.

### 5.2 The real concept: DKG

In a real threshold scheme, members run a **distributed key generation**
protocol: each member contributes randomness, the group ends up with a
single public key and one private share per member, and the full private
key never exists anywhere — not at generation, not at signing, not ever.
Modern threshold signature schemes (for example FROST-style Schnorr
threshold signatures) and threshold decryption schemes follow this
pattern: partial signatures or partial decryptions from *k* members
combine into a result verifiable/decryptable under the group key, without
any party learning the secret.

DKG is modelled conceptually in this repository only: shares are "dealt"
in the narrative sense, the secret is never assembled except in the
labelled toy reconstruction path, and no DKG protocol messages exist.
A real DKG must additionally handle malicious participants (verifiable
secret sharing, complaint rounds, identifiable abort), network
asynchrony, and transcript verification. That is years of standardisation
and implementation work in the real world; see `WHY_NOT_YET.md`.

### 5.3 Share custody assumptions

The model assumes each member's share is exactly as safe as that member's
device and behaviour. It does not model secure enclaves, hardware keys,
backups, or the very common real-world failure where a "share" is a
screenshot in a photo library synced to three clouds. Any real deployment
inherits the custody quality of its weakest *k* members.

## 6. Proposal and approval flow

```
            approve (distinct members, before expiry)
  ┌──────────┐ ───────────────────────────────▶ ┌──────────┐
  │ pending  │                                   │ approved │
  └──────────┘                                   └──────────┘
       │                                               │
       │ expiry ticks elapse                           │ execute
       ▼                                               ▼
  ┌──────────┐                                   (action runs,
  │ expired  │                                    in a real system)
  └──────────┘
```

1. **Propose.** A proposal is created with an identifier and an action
   description. In a real system the action MUST be bound to the approvals
   cryptographically (approvers sign the exact action bytes), or an
   attacker can swap the action after collecting approvals. The toy binds
   approvals to a proposal id only; action substitution is out of scope
   and therefore a real risk this model does not measure.
2. **Approve.** Members approve one at a time, in any order. Each approval
   MUST be from a distinct member of the group. Non-member approvals MUST
   be rejected. Duplicate approvals MUST NOT advance the count.
3. **Reach threshold.** When distinct approvals reach *k*, the proposal
   becomes `approved` and `can_execute` becomes true. With `k > 1`, a
   single member can never execute alone — this is the core invariant and
   the tests assert it directly.
4. **Expire.** Proposals expire after a budget of ticks. An expired
   proposal MUST NOT become executable by later approvals. Expiry bounds
   the window in which stolen or coerced approvals remain useful, at the
   cost of legitimate slow quorums failing and needing to re-propose.
5. **Execute.** Execution is outside the model. A real executor needs
   replay protection (an approved proposal executes once), atomicity
   (no partial execution), and an audit record. The toy provides none of
   these and claims none of these.

Status values are exactly `pending`, `approved`, `expired`. There is no
"rejected" state in the toy: refusal is modelled as absence of approval,
which is realistic (you cannot distinguish refusal from absence, sleep,
or a dead battery) and is exactly why liveness is a threat-model topic
rather than a state-machine topic.

## 7. Threshold signing and decryption (concept)

Two real capabilities hide behind the word "approval":

- **Threshold signing:** *k* members produce partial signatures that
  combine into one signature under the group public key. Verifiers see an
  ordinary signature; they cannot tell (and need not care) which *k*
  members participated. This is how a quorum authorises an action without
  any member holding a complete key.
- **Threshold decryption:** a message encrypted to the group public key
  can be decrypted only when *k* members contribute partial decryptions.
  No single member can read group mail alone; equally, *k − 1* members
  plus an attacker who stole every ciphertext still cannot read it.

The toy implements neither. It models the *counting* rule that both
share — valid only at *k* distinct contributions — and measures workflow
consequences of that rule. Anyone needing the real capabilities should
use a reviewed threshold-cryptography library and a standardised scheme,
not extend this code.

## 8. Expiry, ticks, and latency

Time in the model is discrete ticks. Approvals arrive over ticks, latency
grows with the number of approvals gathered, and proposals expire when
their tick budget runs out. This is a deliberate simplification: real
latency is dominated by human attention (notifications seen, phones
unlocked, context understood), which is heavy-tailed and socially
correlated — members are offline together at night, in meetings, on
flights. The model's `mean_latency_ticks` therefore compares policies
against each other under identical demand; it does not predict wall-clock
latency for any real group.

## 9. Revocation, rotation, and proactive refresh

Shares are not forever. Members leave, devices are replaced, suspicion
accumulates. Three distinct operations are often confused:

- **Revocation** — removing a member's ability to approve future
  proposals. In the workflow model this is a membership change. In a real
  threshold scheme, revocation is hard: an ex-member's share remains
  mathematically valid until the shares are refreshed, so revocation
  without refresh is a policy statement, not a cryptographic fact.
- **Rotation** — issuing fresh shares (possibly to a changed member set,
  possibly with a changed *k*/*n*) such that old shares no longer combine
  with new ones. Rotation MAY keep the same group public key (share
  refresh) or MAY generate a wholly new key (re-keying), which forces
  every verifier and every encrypted archive to migrate.
- **Proactive refresh** — periodically refreshing shares on a schedule,
  so an attacker must steal *k* shares *within one epoch* rather than
  accumulating them slowly over years. This converts share theft from a
  cumulative, silent process into a race against the refresh clock. It is
  one of the strongest real arguments for threshold schemes — and it
  requires every member to participate in refresh ceremonies forever,
  which is one of the strongest practical arguments against them.

The toy models none of these operations as cryptography. They appear in
the threat model because a design that cannot rotate cannot recover, and
a design that cannot recover will eventually be bypassed by its own
users. Any future extension of this repository that adds rotation MUST
state whether old and new shares can be mixed (they must not), and MUST
test that a revoked member's approvals no longer count.

## 10. Measurement rules

Benchmarks in this repository follow these rules so results mean
something:

1. **Identical demand trace.** Every policy faces the same sequence of
   proposals and the same scenario conditions for a given seed. Policies
   differ only in *k*/*n* and the consequences that follow.
2. **Deterministic per seed.** The same seed MUST reproduce the same
   numbers. Seeds are parameters, not secrets.
3. **Refuse to fabricate.** If the simulation core is absent, the
   benchmark and CLI MUST exit non-zero with an explanation rather than
   print plausible-looking invented numbers. (`bench/bench.py` exits 2;
   see Section 12.)
4. **Publish losses.** If a quorum policy is slower or less available
   than `single` in a scenario — and it will be, in several — that result
   is reported with the same prominence as compromise resistance.
5. **Metrics are defined, not vibes.** For each scenario × policy:
   - `availability` — fraction of legitimate proposals that reached a
     quorum and could execute.
   - `compromise_rate` — fraction of trials in which the attacker held
     at least *k* shares (for `single`, at least 1).
   - `mean_latency_ticks` — mean ticks from proposal to quorum, over
     proposals that reached quorum.
   - `approvals_mean` — mean distinct approvals gathered per proposal.
   - `blocked_rate` — fraction of legitimate proposals that did not
     execute (expired, or never reached *k*).
6. **Scenarios are named and fixed:** `normal`, `device_theft`,
   `lost_shares`, `coercion`, `members_offline`, `collusion`. Adding a
   scenario is a design change, not a tuning knob.

Numbers produced under these rules describe the model. They do not
describe any real group's security, and MUST NOT be quoted as if they do.

## 11. Honest limits

- Approvals are modelled, not authenticated. There is no identity, no
  signature, no device binding.
- The Shamir path has a dealer and a reconstruction moment. Real
  threshold schemes have neither.
- No DKG, no verifiable secret sharing, no partial signatures, no
  partial decryptions.
- No revocation, rotation, or proactive refresh as implemented
  operations; Section 9 is conceptual.
- No metadata protection. Who approved, when, and how fast is visible to
  anyone who can see the workflow — see `THREAT_MODEL.md`.
- No protection against *k* colluding or coerced members. That is not a
  bug in the model; it is the definition of a threshold. The threshold
  *is* the trust assumption.
- Latency is ticks, not human time. Availability is a cliff in the model
  because it is a cliff in reality, but the model's cliff edge is cleaner
  than reality's (real members return, recover, and improvise).
- The simulation's attacker gets shares by scenario fiat. Real attackers
  phish, coerce, buy, and wait; the scenarios are stylised, not exhaustive.

## 12. Tooling contract

- `bench/bench.py` imports `quorum.sim.run_benchmark`. If the core is
  absent it exits **2** and refuses to fabricate results. By default it
  prints JSON to stdout; with `--write` it writes `bench/results.json`.
- `bin/quorum` provides `demo`, `bench`, and `sim` subcommands.
  Exit codes: **0** success, **2** refusal because the simulation core is
  absent (nothing fabricated), **1** usage error or other failure.
  `sim` prints one scenario table (default scenario: `normal`).
- Tests for the CLI and benchmark MUST tolerate core absence (skip or
  assert the refusal path), because slices land independently.

## 13. References (concepts, not endorsements)

- Shamir, "How to Share a Secret" (1979) — the educational sharing scheme.
- Feldman / Pedersen verifiable secret sharing — how DKG participants
  check shares without a trusted dealer.
- FROST (Flexible Round-Optimized Schnorr Threshold signatures) — a modern
  threshold signature design; standardisation has been in progress for
  years, which is itself data for `WHY_NOT_YET.md`.
- Proactive secret sharing (Herzberg et al.) — refresh shares so theft
  must happen within one epoch.
- WebAuthn / passkeys — the single-operator, hardware-backed baseline
  compared in `WHY_NOT_YET.md`.

None of these references make this toy a secure system. They are reading
for the real design space this toy points at.
