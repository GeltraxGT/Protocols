# Periscope Protocol

> **RESEARCH TOY — simulation only. Not a sensing product.**

Indirect observation: a hidden observer raises a periscope — mirrors relay
a narrow field of view around/over an obstacle. Raising it buys coverage
and costs exposure: while up, watchers may spot the mast or its glint.
Sweeping scans trade dwell per bearing against total coverage; brief peeks
trade freshness for stealth. Direct sensors see wide and instantly, but
must expose themselves — and cannot see past the obstacle at all.

**Live demo:** https://geltraxgt.github.io/periscope-protocol/
**Spec:** [SPEC.md](SPEC.md) · **Contract:** [CONTRACT.md](CONTRACT.md)

![Demo](docs/screenshots/demo.png)
![Sweeping](docs/screenshots/sweep.gif)

## Design

12-sector ring around an obstacle; the world (obstructed sectors, target
spawns/trajectories, watcher scans, spotting rolls) is pre-generated from
`(scenario, seed)` alone, so every policy faces identical seeded demand.

- `periscope` — 24 ticks up sweeping a 2-sector cone, 3-tick dwell, 12 down.
- `periscope_peek` — 2 ticks up, 1-sector cone, 6 down; bearing advances.
- `direct` — wide exposed sensor, blind into obstructed sectors, 2× signature.
- `fixed_mirror` — always-up fixed 2-sector cone (ablation).

Being spotted forces a 15-tick duck/shutter cooldown: exposure costs
coverage, not just a counter. Scenarios: `open`, `obstructed`, `watchful`,
`busy`, `sparse`, `glint`.

## Benchmark (real run, `bench/results.json`, 8 seeds × 1200 ticks)

Coverage (observed target-ticks) / detection rate / spotted count:

| scenario | periscope | peek | direct | fixed mirror |
|---|---|---|---|---|
| open | 0.110 / 0.966 / 1.5 | 0.020 / 0.393 / 0.8 | **0.733 / 0.988** / 16.4 | 0.155 / 0.334 / 1.4 |
| obstructed | 0.106 / **0.954** / 1.8 | 0.022 / 0.405 / 0.3 | 0.159 / 0.424 / 4.6 | 0.163 / 0.315 / 1.1 |
| watchful | 0.099 / **0.906** / 5.6 | 0.022 / 0.400 / 1.0 | 0.326 / 0.797 / 29.3 | 0.152 / 0.328 / 6.3 |
| busy | 0.108 / 0.755 / 2.3 | 0.020 / 0.242 / 0.3 | **0.401 / 0.908** / 15.1 | 0.153 / 0.474 / 3.1 |
| sparse | 0.102 / **0.931** / 1.8 | 0.022 / 0.427 / 0.1 | 0.442 / 0.763 / 9.4 | 0.157 / 0.346 / 1.6 |
| glint | 0.100 / **0.910** / 7.9 | 0.021 / 0.398 / **0.9** | 0.246 / 0.772 / 42.5 | 0.153 / 0.331 / 11.5 |

Honest reading: **direct dominates coverage wherever line-of-sight
allows** (open 0.733 vs periscope 0.110) and is spotted an order of
magnitude more; under glint it collapses into cooldown (42.5 spotted).
The periscope's win is detection rate when obstructed, watchful or
glinting (0.91–0.95) at a fraction of the spotting — it notices almost
everything eventually, but stares at almost nothing for long, so
target-tick coverage stays ~0.10. **Peeks are stealthiest and see
least**: ~0.02 coverage, ~0.40 detection — a real loss, published.
Fixed mirror beats the periscope on coverage by always staring, while
detecting only a third of targets with ~95-tick staleness. If nobody is
watching and nothing blocks the view, raise no mast at all: just look.

## Run

```sh
./bin/periscope demo
./bin/periscope bench
./bin/periscope sim --policy periscope --scenario obstructed --seed 1
python3 -m unittest discover -s tests
```

## Honest limits

Discrete sectors, no range/optics; watchers scan uniformly at random (no
adaptation, cueing or decoy response — abuse cases in SPEC.md are
documented as unmodelled); targets don't evade; latency is over detected
targets only (undetected count reported alongside); staleness cap and
cooldown are modelling choices; demo mirrors the rules in miniature,
benchmark numbers are authoritative.

## Future work

Adaptive sweep schedules, watcher cueing/adaptation, decoy masts,
range falloff, second implementation against SPEC.md.

MIT licensed.
