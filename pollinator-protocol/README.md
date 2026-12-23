# Pollinator Protocol

Agents carry context between isolated services like pollen. Flowers are services
that never talk to each other; bees are agents with a finite carrying capacity
that visit flowers, pick up grains of context (ideas, config), and deposit them
elsewhere. Cross-pollination is a grain accepted by a flower of a different
species than its origin. Contamination is what happens when a harmful grain
gets accepted — and harmful grains mimic high fitness, so flowers cannot spot
them by looking.

**Simulation.** Everything here is a toy model: no real services, agents, or
data. Numbers describe the simulation, not any deployed system.

**Live demo:** https://geltraxgt.github.io/pollinator-protocol/
**Spec:** [SPEC.md](SPEC.md) (RFC-style, explicitly not IETF)

![Demo](docs/screenshots/demo.png)
![Pollen spreading](docs/screenshots/spread.gif)

## How it works

- **Grains** — context units: `idea | config | contaminant`, origin species,
  fitness 0..1. The `harmful` flag is ground truth for metrics only; flowers
  decide on observable origin/fitness/kind. Contaminants mimic fitness 0.95.
- **Flowers** — isolated services with a species, a knowledge set, and an
  acceptance policy: **open** (accept all), **selective** (own species always;
  foreign only if fitness ≥ 0.7), **strict** (own species only).
- **Bees** — agents, capacity 3 grains, deposit then pick up on each visit.
- **Central registry baseline** — flowers poll a registry that holds every
  submitted grain and distributes it with per-tick bandwidth. Faster, but a
  poisoned registry poisons everyone.
- A target beneficial idea (fitness 0.9) starts at one flower; a contaminant
  starts at another. Deterministic per seed.

## Benchmark (real run, `bench/results.json`, 10 seeds, 60 flowers, 200 ticks)

| config | contaminant | coverage | time to 90% | contamination | cross-pollinations | rejections |
|---|---|---:|---:|---:|---:|---:|
| open | off | 1.000 | 37.8 | 0% | 225 | 0 |
| open | on | 1.000 | 37.9 | **100%** | 270 | 0 |
| selective | off | 1.000 | 22.2 | 0% | 45 | 1,797 |
| selective | on | 1.000 | 23.0 | **100%** | 90 | 1,786 |
| strict | off | 0.248 | never | 0% | 0 | 2,104 |
| strict | on | 0.250 | never | 24.8% | 0 | 2,448 |
| registry | off | 1.000 | 18.0 | 0% | 45 | 180 |
| registry | on | 1.000 | 18.0 | **100%** | 90 | 180 |

### Honest reading

- **Selective does not stop contamination.** The contaminant mimics fitness
  0.95, sails through the ≥0.7 gate, and contamination reaches 100% under
  open, selective, and registry alike. A fitness gate selects *for* forged
  grains. What selective actually does is filter low-fitness foreign config
  (1,786 rejections) — which frees bee capacity, so the good idea spreads
  *faster* than open (23.0 vs 37.9 ticks to 90%). Filtering junk helps speed;
  it is not a security boundary.
- **Strict contains, at the price of the whole point.** Contamination stays
  inside the origin species (24.8%) because nothing crosses species lines —
  cross-pollinations 0, coverage stuck at 0.250. Isolation works exactly as
  well as isolation always works.
- **The registry is fastest and most poisonable.** 18.0 ticks to 90%, and
  100% contamination at the same speed. Centralisation buys speed with blast
  radius and trust concentration.
- Coverage 1.000 everywhere except strict is partly by construction: 200
  ticks, 12 bees, small world. The interesting numbers are time-to-90%,
  contamination, and rejections, not eventual coverage.

## Run it

```sh
./bin/pollinator demo            # one simulation summary
./bin/pollinator demo --policy strict --no-contaminant
./bin/pollinator bench           # regenerate bench/results.json (10 seeds)
python3 -m unittest discover -s tests -v
```

Exit codes: 0 success, 2 core absent (benchmark refuses rather than
fabricates), 1 usage/run failure. Python stdlib only.

## Honest limits

- Simulated flowers/bees/grains; parameters chosen for legibility, not fitted
  to any real system. Bee movement is random foraging, not routing.
- Harm is unobservable by construction; real systems sometimes *can* verify
  content (signatures, tests, provenance) — this model assumes they can't,
  which is the pessimistic case worth studying, not the only case.
- Origin is trusted in the model; origin spoofing is the largest model/reality
  gap (SPEC §9). No identity, no authentication, no persistence, single
  process.
- The demo is a labelled in-browser simulation mirroring the rules, not the
  Python core; its field is smaller (48 flowers).

## Future work

Signed grains with provenance chains, quarantine-and-test acceptance (hold
foreign grains until verified), bee reputation, species-level immunity after
contamination, second implementation against SPEC.md.

MIT licensed. Part of the crazy-concepts series: spec, working implementation,
honest benchmark, losses included.
