# Darkroom Protocol — Specification (Research Toy)

```
Title:        Darkroom Protocol: Rendezvous Without a Directory
Status:       Experimental research toy. Simulation only.
              This document is NOT an IETF RFC, was not produced by
              the IETF, and has no standing in any standards process.
              The RFC-like layout is a writing device only.
Date:         2026-12-13
```

> **RESEARCH TOY — simulation only. Not secure messaging. Do not use for
> real privacy.** Nothing in this document has been reviewed, audited, or
> deployed. Where this spec and `CONTRACT.md` disagree, `CONTRACT.md`
> (the binding slice contract) wins.

## Abstract

Two parties who already share a secret derive a rotating sequence of
dead-drop meeting points from that secret and a clock epoch. Each party
can leave a message at the current drop and later pick up a message the
other party left, asynchronously, without asking any directory who or
where the other party is. Drops rotate on a schedule so that yesterday's
meeting point is useless today. Spam and flooding are resisted, in the
model, by proof-of-work-style postage plus per-drop rate caps.

This repository does not implement a messaging system. It implements a
*simulation* of that idea, so its costs can be measured against a
central-directory baseline and its failure modes can be named honestly
(see `THREAT_MODEL.md` and `WHY_NOT_YET.md`).

## 1. Introduction

A central directory makes rendezvous easy: look up a name, get a current
address. It also makes the directory a single point that knows who talks
to whom, and a single point whose compromise or coercion exposes the
whole graph. Darkroom asks the opposite question: if two parties already
share a secret, can they find each other again with no directory at all,
by both computing the same sequence of meeting points?

The answer modelled here is "yes, at a price". The price — latency,
missed rendezvous under clock skew, drops visited that turn out empty,
spam that still gets through, and an observer who watches drops and
tries to link the parties — is what the simulation exists to measure.
Honest losses are published alongside any wins; a result in which the
directory baseline beats Darkroom on latency or reliability is an
expected and reportable outcome, not a defect to hide.

### 1.1. Non-goals

- Real encryption, real key exchange, or real identity. The shared
  secret is assumed, not established (see the bootstrap problem in
  `THREAT_MODEL.md` §5).
- Transport. There is no network, no server, and no wire format here;
  drops are simulated mailboxes.
- Anonymity against a global observer. The observer model in §9 is
  deliberately weaker than that, and even it may win.
- Standardisation. This is explicitly not an IETF document.

## 2. Terminology

The words MUST, MUST NOT, SHOULD, and MAY below are used in their
ordinary English sense to describe the simulation's rules. They do not
invoke any external requirements-language standard, because this is not
a standard.

- **Party**: one of the two endpoints sharing a secret.
- **Shared secret**: a value both parties hold and nobody else does.
  How they got it is out of scope (§1.1).
- **Epoch**: a discrete time bucket. The simulation advances in ticks;
  an epoch is a span of ticks determined by the rotation schedule (§5).
- **Drop**: a simulated mailbox identified by a derived drop identifier.
  A party leaves a message at a drop or picks messages up from it.
- **Postage**: a proof-of-work-style cost attached to a message, modelled
  as work the sender must spend before the drop accepts the message (§8).
- **Observer**: an adversary who watches drops (which drops receive
  leaves and pickups, and when) and tries to link the two parties (§9).
- **Policy**: a rendezvous strategy under test (§10.1).
- **Scenario**: a set of conditions the policies are run under (§10.2).

## 3. Model overview

```
   shared secret + epoch ──derive──▶ drop id for this epoch
                                          │
        party A ──leave──▶  [ drop ]  ◀──pickup── party B
                                          │
        epoch advances ──▶ new drop id; old drop expires
```

Both parties run the same derivation (§4), so they independently arrive
at the same drop for the same epoch. Neither party registers anywhere.
A message left at a drop remains available until it is picked up or the
drop expires (§6). Because the parties are asynchronous, the sender may
leave a message in one epoch and the receiver may only visit in a later
one; the clock-skew tolerance window (§7) exists so that small
disagreements about "what epoch is it?" do not silently break rendezvous.

## 4. Drop derivation

The drop identifier for an epoch is derived from the shared secret and
the epoch, modelled with `hashlib` in an HMAC style:

```
drop_id = HMAC(secret, "darkroom/drop" || epoch || counter)
```

- The derivation MUST be deterministic: same secret, same epoch, same
  counter ⇒ same drop. This is the entire rendezvous mechanism.
- The derivation MUST be one-way in the model: knowing a drop id MUST
  NOT reveal the secret or let an observer compute other epochs' drops.
  (Whether a real construction would achieve this against real
  adversaries is not claimed; see `THREAT_MODEL.md` §2.)
- The counter distinguishes multiple drops within one epoch (for
  example, a leave-drop and a pickup-drop, or overflow drops), so that
  one epoch need not mean one mailbox.
- Domain separation (the `"darkroom/drop"` label, or equivalent) SHOULD
  be used so drop ids cannot be confused with values derived for other
  purposes from the same secret.

Drop ids are identifiers in a simulation, not addresses. No party is
named by a drop id, and a drop id SHOULD NOT be treated as an identity.

## 5. Rotation schedules

Drops rotate: each epoch has its own drop ids, and expired epochs'
drops stop accepting or serving messages (§6). The simulation provides
three schedule speeds:

- **slow** — long epochs. Fewer drops to visit, more time to pick up,
  but a watched drop stays useful to an observer for longer.
- **medium** — the default trade-off point.
- **fast** — short epochs. A watched or predicted drop expires quickly,
  but parties must visit more drops and a small clock disagreement is
  more likely to put them in different epochs.

Exact epoch lengths in ticks are simulation parameters chosen by the
core implementation, not security parameters. Any published result
MUST state the schedule it was measured under; comparing a fast-rotation
Darkroom run against a slow-rotation run as if they were the same
policy is a reporting error.

## 6. Leave, pickup, and expiry

- **Leave**: a party deposits a message at the current epoch's drop,
  paying postage (§8). The drop stores it until pickup or expiry.
- **Pickup**: a party visits the current epoch's drop (and, within the
  tolerance window, neighbouring epochs' drops) and collects any
  messages waiting there.
- **Expiry**: a drop stops serving messages after its epoch plus the
  tolerance window has passed. A message not picked up by then is lost
  in the model — expiry is a real cost, and rendezvous success (§10.3)
  counts it.

Asynchrony is the point and the problem: the sender cannot know whether
the receiver visited, and the receiver cannot know whether a message is
waiting without visiting. Empty visits are therefore a measured cost
("drops visited", §10.3), not an implementation detail.

## 7. Clock-skew tolerance window

The parties' clocks may disagree. If A thinks it is epoch *n* and B
thinks it is epoch *n+1*, a naive derivation puts them at different
drops and rendezvous fails silently. The tolerance window mitigates
this: a party visiting for epoch *n* also checks the drops for a small
number of neighbouring epochs.

The window is a trade-off, and the simulation MUST expose it as one:

- A wider window tolerates more skew and rescues more rendezvous.
- A wider window also means more drops visited per pickup, more chances
  for an observer to see the same party at related drops, and a longer
  period during which a predicted drop remains useful.

The `clock_skew` scenario (§10.2) exists to measure where this trade-off
breaks; a result showing rendezvous collapsing past some skew is
expected and MUST be reported, not tuned away.

## 8. Postage and rate caps (spam defence)

Anyone who can guess or learn a drop id could flood it. The model
resists this with two mechanisms:

- **Postage**: leaving a message costs proof-of-work-style effort.
  Legitimate parties pay it occasionally; a flooder must pay it per
  spam message, so flooding scales in cost with volume.
- **Rate caps**: a drop accepts only a bounded number of messages per
  epoch, so even a flooder willing to pay postage cannot fill a drop
  without bound.

Neither mechanism is free. Postage taxes legitimate senders too, and a
rate cap that stops a flood can also refuse a legitimate message that
arrives after the cap is reached — an attacker can spend the cap on
purpose. The `darkroom_no_postage` ablation policy (§10.1) exists to
show how much of any spam resistance is actually due to postage, and
the `sybil_flood` scenario (§10.2) exists to show where both mechanisms
fail anyway.

## 9. Observer model

The observer watches drops: which drops receive leaves, which receive
pickups, and at what ticks. The observer does not know the shared
secret and cannot derive future drops directly — but it can try to
*link* the two parties by correlating leave and pickup patterns across
drops and epochs (for example, a leave at one drop reliably followed by
a pickup at the next epoch's drop).

Observer link accuracy (§10.3) measures how often that linking succeeds
in the model. This observer is weaker than a real global passive
adversary with full network visibility; results against this observer
MUST NOT be presented as anonymity guarantees. See `THREAT_MODEL.md`
§4 for the fuller traffic-analysis discussion.

## 10. Simulation interface

### 10.1. Policies

- `darkroom` — rotating derived drops, postage and rate caps on.
- `darkroom_no_postage` — the same, with postage removed (ablation).
  Any claim that postage helps MUST be supported by this comparison.
- `directory` — the central-directory baseline: rendezvous via a
  directory that knows the parties. Expected to win on latency and
  reliability; expected to lose on "who knows the graph". Both halves
  MUST be reported.

### 10.2. Scenarios

- `calm` — no attack, no skew; the best case.
- `fast_rotation` — short epochs; measures the cost of rotating quickly.
- `clock_skew` — the parties' clocks disagree; measures §7's window.
- `sybil_flood` — many fake senders flood drops; measures §8.
- `observer_watch` — the §9 observer is active and trying to link.
- `predictor` — the adversary has a leaked fragment of the schedule
  (some future drop ids) and exploits it; see `THREAT_MODEL.md` §2.

### 10.3. API and metrics

The core (Slice A) exposes:

```python
run_simulation(policy, scenario, seed=...) -> dict
```

The returned dict MUST be JSON-serialisable and MUST report, in some
form, at least:

- rendezvous success (did messages get picked up before expiry?),
- latency in ticks (leave → pickup),
- observer link accuracy,
- spam delivered (spam that reached a party despite §8),
- drops visited (the empty-visit cost of §6).

Demand MUST be identical across policies for a given seed — the same
seeded workload run against `darkroom`, `darkroom_no_postage`, and
`directory` — so differences are attributable to the policy, not to
luck. Benchmarks (`bench/bench.py`) record the core's returned dicts
verbatim; they MUST NOT invent, round into existence, or backfill
numbers the core did not produce. Without the core, the benchmark and
CLI refuse to run (exit code 2) rather than fabricate results.

### 10.4. Command-line interface

```
bin/darkroom demo                  # one small illustrative run
bin/darkroom bench                 # full policy × scenario benchmark
bin/darkroom sim [--policy P] [--scenario S] [--seed N]
```

Exit codes: `0` success; `2` refusal because the core simulation is
absent (no numbers are produced); `1` usage error or runtime failure.
`bench/bench.py` follows the same convention and writes
`bench/results.json` only from real core output.

## 11. Security considerations

This entire document is a security consideration, and the honest summary
is: do not use this for anything real. The specific attacks modelled —
rendezvous prediction from leaked schedule fragments, Sybil flooding,
traffic analysis at drops, and the bootstrap/discovery problem of
establishing the shared secret in the first place — are detailed in
`THREAT_MODEL.md`. The reasons a system like this is not ready to be
real, even in principle, are in `WHY_NOT_YET.md`.

## 12. IANA considerations

None. This is not an IETF document and requests no registries, code
points, or assignments of any kind.

## 13. References

- `CONTRACT.md` — the binding slice contract for this repository.
- `THREAT_MODEL.md` — attacks and adversary assumptions.
- `WHY_NOT_YET.md` — why this remains a research toy.

No external references are cited, deliberately: this spec describes a
self-contained simulation, and dressing it in citations to real
anonymous-communication literature would imply a lineage and a level of
review it does not have.
