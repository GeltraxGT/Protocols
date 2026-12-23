# Mirage Protocol

> ## ⚠ RESEARCH TOY — NOT A SECURITY PRODUCT
>
> **Nothing here protects anyone.** Mirage Protocol is a simulation of
> plausible-deniability communication — decoy volumes, duress keys,
> traffic mirages — built to study why deniability largely **fails** in
> practice: metadata, behaviour, believability decay, and the sheer
> upkeep of a second digital life. The container layering is a toy
> XOR-stream stand-in, **explicitly not cryptography**. This is not a
> product, not advice, and contains **no instructions to evade law** or
> defeat lawful process. Where disclosure is legally required,
> deniability is not a loophole — it can be a liability. Anyone facing a
> real coercion, search, or disclosure situation needs a lawyer and
> established digital-safety organisations, not this repository.

Decoy / plausible-deniability communication, modelled and benchmarked
against plain end-to-end encryption on identical seeded demand — with
the losses published first, because the losses are the finding.

**Live demo:** <https://geltraxgt.github.io/mirage-protocol/> ·
**Spec:** [`SPEC.md`](SPEC.md) · **Threat model:**
[`THREAT_MODEL.md`](THREAT_MODEL.md) · **Why not yet:**
[`WHY_NOT_YET.md`](WHY_NOT_YET.md) · **Contract:**
[`CONTRACT.md`](CONTRACT.md)

![Demo: believability decaying over 180 days, ending in the duress-key view](docs/screenshots/demo.gif)

## The idea being modelled

Every container decrypts to an innocent **decoy volume** under a duress
key and the **real volume** under the true key. Optionally, **traffic
mirages** (constant-rate cover traffic) blur the network pattern. Three
policies are replayed over identical seeded demand:

| Policy | Meaning |
|---|---|
| `plain` | Plain end-to-end encryption. No decoy, no mirage. The honest baseline. |
| `deniable` | Decoy volume + duress key, no cover traffic. |
| `deniable_mirage` | Decoy volume + duress key + traffic mirages. |

…under five scenarios: `casual`, `coercion` (duress-key disclosure
demanded), `forensic` (device imaged, decoy analysed), `long_term`
(months of use, maintenance fatigue), and `metadata_rich` (network
observer). Decoy believability decays every tick the decoy is not
actively maintained; detection rises with staleness, behavioural
mismatch, and metadata exposure. See [`SPEC.md`](SPEC.md) for the full
model (RFC-style layout, explicitly **not** an IETF document).

![Container cross-section beside the believability-decay chart, long-term scenario](docs/screenshots/02-container-and-decay.png)

## Benchmark — honest numbers, losses included

Real output of `./bin/mirage bench` (seed 42, 200 ticks, 3 policies ×
5 scenarios = 15 runs; identical seeded demand — 288 real messages
delivered under every policy). Full machine-readable results:
[`bench/results.json`](bench/results.json). These numbers compare
policies **inside the model only**; no parameter is calibrated against
a real adversary, real forensics, or real human behaviour.

| Scenario | Policy | Overhead ×plain | Decoy believability (final / min) | Detection prob. | Metadata leak | Maintenance actions | Usability cost |
|---|---|---:|---:|---:|---:|---:|---:|
| casual | plain | 1.00× | — (no decoy) | 0.07 | 0.35 | 0 | 0.05 |
| casual | deniable | 2.06× | 0.89 / 0.84 | 0.03 | 0.26 | 83 | 0.50 |
| casual | deniable_mirage | 4.80× | 0.89 / 0.84 | 0.03 | 0.18 | 83 | 0.68 |
| coercion | plain | 1.00× | — (no decoy) | 0.55 | 0.55 | 0 | 0.05 |
| coercion | deniable | 2.06× | 0.92 / 0.86 | **0.19** | 0.41 | 104 | 0.53 |
| coercion | deniable_mirage | 4.80× | 0.92 / 0.86 | 0.18 | 0.29 | 104 | 0.71 |
| forensic | plain | 1.00× | — (no decoy) | 0.89 | 0.70 | 0 | 0.05 |
| forensic | deniable | 2.06× | 0.88 / 0.85 | 0.39 | 0.52 | 93 | 0.52 |
| forensic | deniable_mirage | 4.80× | 0.88 / 0.85 | 0.37 | 0.36 | 93 | 0.70 |
| long_term | plain | 1.00× | — (no decoy) | 0.51 | 0.60 | 0 | 0.05 |
| long_term | deniable | 2.06× | **0.53 / 0.53** | 0.36 | 0.45 | 45 | 0.56 |
| long_term | deniable_mirage | 4.80× | **0.53 / 0.53** | 0.35 | 0.31 | 45 | 0.74 |
| metadata_rich | plain | 1.00× | — (no decoy) | 0.65 | 0.95 | 0 | 0.05 |
| metadata_rich | deniable | 2.06× | 0.89 / 0.83 | 0.37 | 0.71 | 83 | 0.50 |
| metadata_rich | deniable_mirage | 4.80× | 0.89 / 0.83 | 0.33 | 0.49 | 83 | 0.68 |

### Where deniability loses

- **Overhead is brutal and unconditional.** The decoy alone costs
  **2.06×** the bytes of plain E2E in every scenario; adding traffic
  mirages costs **4.80×**. You pay it on casual days too, where plain
  detection is already 0.07 and the decoy buys almost nothing (0.03).
- **Long-term believability collapses.** Short scenarios end at
  0.88–0.92 believability; `long_term` ends at **0.53** (final = min —
  still falling when the run ends). Maintenance fatigue is the
  mechanism: only 45 upkeep actions happen in 200 ticks, versus 83–104
  elsewhere, yet usability cost is the *highest* of any scenario
  (0.56 deniable / 0.74 mirage, vs 0.05 for plain). Time is the
  adversary; the decoy is a second life nobody keeps living.
- **Metadata has a floor cover traffic cannot break.** In
  `metadata_rich`, mirages cut leak from 0.95 (plain) to 0.49 — halved,
  not erased, at 4.80× the bytes. A decoy volume alone barely helps
  (0.71): content deniability with rich metadata is a locked diary in a
  glass box. Even in `casual`, leak floors at 0.18.
- **Forensics still wins often.** Detection falls from 0.89 (plain) to
  0.39 (deniable) — better, and still roughly a two-in-five chance the
  decoy is seen through by staleness and behavioural mismatch alone,
  in a model far poorer than real forensic analysis.
- **Mirages never maintain the decoy.** Believability is identical
  with and without cover traffic in every row; the extra ~2.3× bytes
  over `deniable` buys detection improvements of only 0.002–0.034.

### The one clear help

- **Coercion** is where the concept earns its keep *inside the model*:
  detection drops from **0.55 (plain, nothing else to show) to 0.19
  (deniable)**, with believability at its peak (0.92) because the
  encounter comes before decay and fatigue do their work. Even there,
  mirages add almost nothing (0.18) for more than double the bytes —
  and the model says nothing about whether presenting a decoy ends a
  real confrontation, or whether the law permits it. See
  [`THREAT_MODEL.md`](THREAT_MODEL.md) §2.1 before reading anything
  into that number.

![Duress-key view: decoy only, real layer masked as free space in the model](docs/screenshots/03-duress-reveal.png)

## Demo

**<https://geltraxgt.github.io/mirage-protocol/>** — container
cross-section (real vs decoy), duress-key reveal, believability decay
over 180 days, policy/scenario toggles on one identical seeded trace,
counters in words, keyboard support (`P` play/pause, `D` duress key),
reduced-motion respect, zero external resources. The in-browser model
mirrors `CONTRACT.md`; the benchmark above is the measured Python core.

![Counters in words for deniable + mirage under metadata-rich observation](docs/screenshots/04-mirage-metadata-counters.png)

## Run it

Stdlib-only Python (3.10+); no dependencies, nothing to install.

```sh
git clone https://github.com/GeltraxGT/mirage-protocol.git
cd mirage-protocol

./bin/mirage demo                                  # all policies, coercion
./bin/mirage demo --scenario long_term
./bin/mirage sim --policy deniable_mirage --scenario metadata_rich
./bin/mirage bench                                 # writes bench/results.json
python3 -m unittest discover -s tests -v           # 53 tests
```

Exit codes: `0` success, `2` refusal (core missing — numbers are never
fabricated), `1` usage/runtime error. Or use the core directly:

```python
from mirage import run_simulation, run_trace
run_simulation("deniable", "coercion", seed=42, ticks=200)
```

## Ethics and limits

Studying why deniability fails is legitimate research; shipping a
half-working deniability tool people might trust with their safety
would not be. Hence the banner, the toy layering labelled
not-cryptography, and losses published alongside the one win.

- **Legal limits are real limits.** Compelled-disclosure law,
  border/search powers, and employer/school device rules vary by
  jurisdiction and can make deniability legally irrelevant — or itself
  unlawful to attempt. This repo gives no legal advice and no evasion
  guidance.
- **Social limits are real limits.** A detected or suspected decoy can
  escalate a confrontation and destroy trust. The simulation scores
  none of that; absence from the model is not absence from life.
- **The meta-tell:** software that advertises deniability invites the
  question "where is the other volume?" A known deniable system gives
  an adversary reason to disbelieve any single volume.
- Full treatment: [`THREAT_MODEL.md`](THREAT_MODEL.md) (coercion,
  forensics, decoy detection, metadata, behaviour) and
  [`WHY_NOT_YET.md`](WHY_NOT_YET.md) (usability burden, decay,
  metadata, legal/social walls, years of research needed).

## Future work

Honestly scoped, a responsible deniability system would need years of
specialist work — peer-reviewed constructions under forensic adversary
models, whole-device consistency research, longitudinal usability
studies, metadata protection that composes at tolerable overhead, and
per-jurisdiction legal analysis — with no guarantee the answer is ever
"ship it." Within this toy, plausible next steps are narrower:

- Sensitivity sweeps (seed, ticks, maintenance probability) to show
  which conclusions are structural and which are parameter artefacts.
- A behavioural-mismatch model driven by cross-volume activity
  correlation rather than a scalar tell weight.
- Calibrating decay against published deniable-storage failure studies
  instead of hand-picked rates — and publishing where the model then
  disagrees with them.

## Layout

```
mirage/          simulation core + toy container (not cryptography)
bench/           benchmark runner + results.json (3 policies × 5 scenarios)
bin/mirage       CLI: demo | bench | sim
web/             static demo (root index.html redirects here)
tests/           53 unittest tests
docs/screenshots demo screenshots + GIF
SPEC.md  THREAT_MODEL.md  WHY_NOT_YET.md  CONTRACT.md
```

MIT licensed — see [`LICENSE`](LICENSE). The licence covers the code;
it does not turn a research toy into a security product.
