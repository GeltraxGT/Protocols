# Aegis Protocol

> **RESEARCH TOY — simulation only. Not cryptography. Do not use in production.**
> No real post-quantum implementation is claimed or shipped: there is no real
> ML-KEM, ML-DSA, X25519, or key exchange here at all. Suite sizes and costs
> are *modelled* from public known figures (labelled as modelled throughout),
> not measured from an implementation. Nothing in this repo protects traffic.

A modular toy model of a next-gen handshake suite: hybrid classical +
post-quantum suite negotiation, policy floors that refuse rather than silently
downgrade, transcript binding, a downgrade-attack simulation with an ablation
switch, rotating suite schedules (crypto-agility drill), and a
harvest-now-decrypt-later (HNDL) exposure model — benchmarked, honestly,
against a modelled TLS 1.3 baseline. The point is to make the *costs and
failure modes* of these ideas countable: handshake bytes, refusal behaviour,
attack detection counts. The headline result is a loss, published as such:
the hybrid suites cost roughly **47–53× the modelled handshake bytes** of the
classical baseline.

![Negotiation demo: hybrid suite negotiated](docs/screenshots/demo.png)

![Attacker strips strong suites: detected and refused](docs/screenshots/attack.png)

![Negotiation sequence: ready → negotiated → attacker armed → detected/refused → ablation → downgrade succeeded](docs/screenshots/negotiation.gif)

## Why

Real handshake design is being renegotiated in public: hybrid classical+PQ key
establishment, downgrade protection, and algorithm agility all trade bytes,
latency, and interoperability against future-proofing. Aegis is a small,
readable simulation of those trade-offs — negotiation rules, floors,
transcript checks, epoch rotation — where every number is an explicit
modelling input you can inspect and change, and where the failure modes
(ablation downgrade, epoch-skew refusals, PQ-only interop breakage) are
counted, never hidden. It is a teaching/research toy, not a protocol proposal:
see [SPEC.md](SPEC.md) (RFC-style sketch, explicitly not an IETF document),
[THREAT_MODEL.md](THREAT_MODEL.md), and [WHY_NOT_YET.md](WHY_NOT_YET.md) for
why the world is not using anything like this tomorrow.

**Demo:** [web/](web/) in this repo, or live at
<https://geltraxgt.github.io/aegis-protocol/> — arm the attacker to strip the
strong suites from the ClientHello, watch transcript binding detect and refuse
it, then switch binding off (ablation) and watch the same attack succeed.

## Modules

| Module | What it models |
|---|---|
| `aegis/core.py` — suite registry | Suites as data: classical KEM, PQ KEM (or none), signature, AEAD, modelled keyshare/ciphertext/signature/certificate bytes, modelled compute cost, security-level label, `quantum_resistant` flag. Adding a suite is a registry entry, not a code branch. |
| `aegis/core.py` — negotiation | `negotiate(client, server, policy)` under `prefer_strongest`, `prefer_hybrid`, `pq_required`, or `interop`. Never silently falls below the policy floor: below-floor outcomes are refusals with a human-readable reason. |
| `aegis/core.py` — transcript binding | `transcript_hash(messages)` (SHA-256 over a canonical encoding) and `verify_transcript(client_view, server_view)`; a stripped ClientHello makes the two views disagree. |
| `aegis/core.py` — downgrade sim | `simulate_downgrade(...)`: attacker strips strong suites; with binding + floor it is detected/refused, without binding (ablation flag) it succeeds — counted either way. |
| `aegis/core.py` — epoch rotation | `suite_for_epoch` / `negotiate_epochs`: preferred suite rotates on a schedule; adjacent epochs still negotiate (overlap window), peers skewed further refuse. |
| `aegis/core.py` — HNDL model | `hndl_risk` / `hndl_assessment`: exposed years if recorded classical-only traffic meets a quantum adversary before its secrecy lifetime expires. |
| `aegis/core.py` — benchmark | `run_benchmark(seed=42, trials=200)`: per-suite modelled bytes/latency vs the TLS 1.3 model, attack-scenario counts over seeded trials, HNDL table. Deterministic for a seed, JSON-serialisable. |
| `bin/aegis` | CLI: `demo`, `bench`, `sim`. Refuses (exit 2) rather than fabricating numbers if the core is absent. |
| `bench/bench.py` | Writes [`bench/results.json`](bench/results.json) from the real core; same refusal behaviour. |
| `web/` | In-browser negotiation-shield demo (attacker + ablation toggles, epoch sliders, modelled byte bars). Zero external resources; status in words, never colour alone. Its byte accounting matches the Python core, so the bars agree with `bench/results.json`. |

## Suites (all figures modelled)

Modelled public figures used as accounting inputs: X25519 share 32 B;
ML-KEM-768 encapsulation key 1184 B, ciphertext 1088 B; ML-KEM-1024 ek
1568 B, ct 1568 B; ML-DSA-65 signature 3309 B, public key 1952 B; Ed25519
signature 64 B, public key 32 B. Handshake bytes = client keyshare + server
keyshare + signature + certificate public key, excluding record framing.
These are *modelled* sizes, not measurements.

| Suite | Classical | PQ | Signature | AEAD | Quantum-resistant (model label) |
|---|---|---|---|---|---|
| `tls13-x25519` | X25519 | — | Ed25519 | AES-128-GCM | no |
| `aegis-hybrid-768` | X25519 | ML-KEM-768 | ML-DSA-65 | AES-256-GCM | yes |
| `aegis-hybrid-1024` | X25519 | ML-KEM-1024 | ML-DSA-65 | AES-256-GCM | yes |
| `aegis-pq-only-768` | — | ML-KEM-768 | ML-DSA-65 | AES-256-GCM | yes |
| `aegis-legacy-rsa` | RSA-2048 key transport (legacy model) | — | RSA PKCS#1 v1.5 (legacy model) | AES-128-CBC (legacy model) | no |

## Benchmark (modelled, seed 42, 200 trials)

Real output of `python3 bench/bench.py` / `./bin/aegis bench` against the
merged core, committed as [`bench/results.json`](bench/results.json). The
*counts* are real simulation outcomes; the *byte/latency figures* they are
computed from are modelled, not measured.

### Handshake size and modelled latency vs the TLS 1.3 model

| Suite | Client B (modelled) | Server B (modelled) | Handshake B (modelled) | Bytes vs baseline | Modelled latency units | Latency vs baseline | Modelled 1200 B packets |
|---|---:|---:|---:|---:|---:|---:|---:|
| `tls13-x25519` (baseline) | 32 | 128 | 160 | 1.00× | 1.1067 | 1.00× | 1 |
| `aegis-hybrid-768` | 1,216 | 6,381 | 7,597 | **47.48×** | 7.8647 | 7.11× | 7 |
| `aegis-hybrid-1024` | 1,600 | 6,861 | 8,461 | **52.88×** | 9.2407 | 8.35× | 8 |
| `aegis-pq-only-768` | 1,184 | 6,349 | 7,533 | 47.08× | 7.4220 | 6.71× | 7 |
| `aegis-legacy-rsa` | 256 | 550 | 806 | 5.04× | 1.3373 | 1.21× | 1 |

The dominant cost is not the KEM: ML-DSA-65 signature + certificate public
key alone are 3309 + 1952 = 5,261 modelled bytes — about 69% of the entire
`aegis-hybrid-768` handshake. Dropping the classical component
(`aegis-pq-only-768`) saves almost nothing (7,533 vs 7,597 B) while giving up
the classical fallback.

### Attack scenarios (seeded simulation, 200 trials each)

| Scenario | Succeeded | Detected | Refused | Notes |
|---|---:|---:|---:|---|
| Downgrade with transcript binding | **0/200** | 200/200 | 200/200 | Stripping strong suites is exposed by the transcript mismatch; no weak connection is made. |
| Downgrade without binding (ablation) | **200/200** | 0/200 | 0/200 | Same attack, shield off: every trial is forced down to a weak suite. This is the failure the binding exists to prevent — counted, not hidden. |
| Suite stripping vs `pq_required` floor | 0/200 | 0/200 | 200/200 | Even undetected, the floor refuses a classical-only outcome instead of falling back silently. |
| Epoch skew (rotation) | — | — | 118/200 refused | 82/200 negotiated (adjacent epochs, inside the overlap window); peers skewed beyond it refuse. Rotation buys agility with real refusal failures. |

### Harvest-now-decrypt-later (modelled)

For a 25-year secrecy requirement, recorded classical-only traffic
(`tls13-x25519`, `aegis-legacy-rsa`) is exposed for **15.0 modelled years**
if a quantum adversary arrives 10 years after recording, and **10.0 years**
if it arrives after 15. Hybrid and PQ-only suites show 0 exposed years at
every secrecy/arrival combination in the table — in the model, by
construction of the `quantum_resistant` label, not by any proof. Short
secrecy lifetimes (5–10 years) show 0 exposed years even for classical
suites at these arrival times, which is exactly the HNDL argument: exposure
depends on how long the secret must live, not just on when quantum arrives.

## Honest losses and limits

- **Hybrid costs ~47–53× the modelled handshake bytes** of the TLS 1.3 model
  (7,597–8,461 B vs 160 B) and ~7–8× the modelled latency units, dominated by
  the ML-DSA-65 certificate/signature bytes (5,261 B), not the ML-KEM
  keyshares. Modelled packets at 1200 B go from 1 to 7–8 — fragmentation and
  middlebox breakage on large ClientHellos are real-world consequences this
  toy only counts, not simulates.
- **PQ-only breaks interop** with classical-only peers, and saves almost no
  bytes over hybrid in this accounting — the worst trade in the table.
- **Rotation causes refusals:** 118/200 seeded epoch-skew trials refused.
  Agility drills have an availability price; peers too far apart simply
  cannot talk.
- **Modelled, not measured.** Every size/cost is an accounting input from
  public known figures; latency units are invented (compute term + size
  term). No implementation was timed, because there is no implementation.
- **No real post-quantum anything.** No ML-KEM/ML-DSA/X25519 operations, no
  hybrid combiner, no shared secret, no AEAD, no authentication. The
  `quantum_resistant` flag is a modelling label. Transcript hashing uses
  SHA-256 over toy messages; that does not make this a secure protocol.
- The downgrade "detection" is only as meaningful as the toy transcript
  model; real downgrade protection is subtler (see
  [THREAT_MODEL.md](THREAT_MODEL.md) for what Aegis does not solve).

## Run it

```sh
./bin/aegis demo    # negotiation examples + attack-scenario counts
./bin/aegis bench   # writes bench/results.json (seed 42)
./bin/aegis sim     # full simulation summary in words
python3 bench/bench.py
python3 -m unittest discover -s tests -v   # 47 tests
python3 -m http.server 8000                # then open /web/ for the demo
```

No dependencies beyond Python 3.10+ standard library. The CLI and bench
script refuse (exit 2) if the `aegis` core package is missing, rather than
printing invented numbers.

## Docs

- [SPEC.md](SPEC.md) — RFC-style specification sketch (explicitly not IETF)
- [THREAT_MODEL.md](THREAT_MODEL.md) — downgrade, HNDL, stripping, epoch
  skew, middleboxes, and what Aegis does not solve
- [WHY_NOT_YET.md](WHY_NOT_YET.md) — PQ migration timelines, size/fragmentation,
  standardisation status, ossification, library/HSM support
- [CONTRACT.md](CONTRACT.md) — the binding build contract for the slices
- [bench/results.json](bench/results.json) — committed benchmark output
- Demo: [web/](web/) · <https://geltraxgt.github.io/aegis-protocol/>

## Licence

MIT — see [LICENSE](LICENSE).
