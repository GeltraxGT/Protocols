# Quorum Protocol

> **RESEARCH TOY — do not use in production.** No real threshold
> signatures, no real key material, no security claim. Shamir sharing and
> the approval workflow are modelled for education.

**Live demo:** https://geltraxgt.github.io/quorum-protocol/
**Spec:** [SPEC.md](SPEC.md) · **Threat model:** [THREAT_MODEL.md](THREAT_MODEL.md) · **Why not yet:** [WHY_NOT_YET.md](WHY_NOT_YET.md)

Threshold communication: a message or action is valid only with **k-of-n
approvals**. No single device or person can send, decrypt, or authorise
alone. Stealing or coercing fewer than k members gains nothing; losing
more than n-k members means the group can never act again. That symmetry —
compromise resistance bought with an availability cliff — is the whole
design, and the benchmark prices both sides.

![Demo](docs/screenshots/demo.png)
![Quorum assembling](docs/screenshots/quorum.gif)

## What is here

- `quorum/shamir.py` — Shamir secret sharing over GF(2^127-1): any k
  shares reconstruct, k-1 do not. (A real system would use distributed
  key generation so no dealer ever holds the secret; see SPEC.)
- `quorum/workflow.py` — proposal/approval state machine: distinct
  approvals, duplicate/non-member rejection, expiry ticks, execute only
  at >= k.
- `quorum/sim.py` — deterministic simulation, identical seeded demand
  across policies, attack scenarios (theft, coercion, collusion, lost
  shares, members offline).
- `SPEC.md` / `THREAT_MODEL.md` / `WHY_NOT_YET.md` — protocol shape,
  collusion/coercion/liveness analysis, and why threshold-everything is
  not the default (UX friction, recovery paradox, standardisation years).
- `web/` — interactive demo: assemble a quorum, steal shares, coerce,
  take members offline, watch the cliff.
- `bin/quorum demo|bench|sim` — CLI. Bench refuses to fabricate without
  the core.

## Benchmark (real run, `bench/results.json`, 5 seeds, 200 proposals each)

Availability / compromise rate / mean latency (ticks):

| scenario | single | 2-of-3 | 3-of-5 | 4-of-7 |
|---|---|---|---|---|
| normal | 1.000 / 0.000 / 2.49 | 0.996 / 0.000 / 3.99 | 0.980 / 0.000 / 5.34 | 0.916 / 0.000 / 6.51 |
| device_theft | 1.000 / 1.000 / 2.49 | 0.996 / 0.231 / 3.99 | 0.980 / 0.000 / 5.34 | 0.916 / 0.000 / 6.51 |
| lost_shares | 0.705 / 0.000 / 2.88 | 0.766 / 0.000 / 4.62 | 0.782 / 0.000 / 6.15 | 0.668 / 0.000 / 7.37 |
| coercion | 1.000 / 1.000 / 2.49 | 0.996 / 0.547 / 3.99 | 0.980 / 0.205 / 5.34 | 0.916 / 0.000 / 6.51 |
| members_offline | 0.651 / 0.000 / 3.21 | 0.682 / 0.000 / 5.23 | 0.625 / 0.000 / 6.77 | 0.440 / 0.000 / 7.93 |
| collusion | 1.000 / 0.406 / 2.49 | 0.996 / 0.360 / 3.99 | 0.980 / 0.312 / 5.34 | 0.916 / 0.285 / 6.51 |

Honest reading:

- **Single key is fastest and, under theft or coercion, fully
  compromised (1.000).** One stolen device is total loss. That is the
  failure quorum exists to remove.
- **3-of-5 removes theft compromise entirely in this model** and cuts
  coercion compromise to ~0.21, at ~2.1x the latency of single and a
  small availability cost in normal operation.
- **Bigger is not better: 4-of-7 falls off the availability cliff** —
  members-offline availability ~0.44. Gathering four slow approvals
  inside the expiry window often fails even when enough members exist.
- **Redundancy cuts both ways:** under independent share loss, 2-of-3
  and 3-of-5 are slightly *more* available than single (any of n can
  answer), until the threshold outgrows the surviving pool.
- **Collusion never reaches zero.** If 40% of members independently
  collude, larger quorums only dilute compromise; correlated members
  (same employer, same jurisdiction, same family) break the independence
  assumption entirely — see THREAT_MODEL.
- Latency is structural: approvals are gathered from humans/devices
  sequentially in this model. Threshold signing removes the single point
  of compromise, not the wait.

## Run it

```sh
python3 -m unittest discover -s tests -v
./bin/quorum demo
./bin/quorum sim device_theft
python3 bench/bench.py --write   # regenerate bench/results.json
```

## Honest limits

Simulation only: invented attack probabilities, tick latency, scalar
availability; approvals are modelled, not authenticated; Shamir dealer
in the toy knows the secret (DKG discussed, not implemented); no real
threshold signature/decryption, network, identity, or recovery ceremony
is measured. Constants are documented in `quorum/sim.py`; the shape of
the tradeoff is the result, not the absolute numbers.

MIT. Part of the crazy-protocols series: spec, working implementation,
honest benchmark, losses included.
