# Codebase Ecosystem

Repos as organisms: modules compete and cooperate, dead code starves,
useful code spreads, and the codebase evolves under selection pressure.
Ecosystem health is measured, not vibes.

**Live demo:** https://geltraxgt.github.io/codebase-ecosystem/ —
watch organisms (radius = size, colour = species, grey cross = dead code)
evolve under managed vs static regimes. In-browser simulation, labelled.

![Demo](docs/screenshots/demo.png)
![Evolution](docs/screenshots/ecosystem.gif)

## The model

Each module is an organism with size (LOC), usage, quality, energy and
dependencies. Fitness is `usage * quality / (1 + size/600)` — useful,
well-made, lean code is fit; dead code has fitness near zero and size is a
metabolic cost. Every generation: modules age, gain or lose energy by
fitness, starve at zero energy, fit modules reproduce with mutation
(large mutations speciate), cooperation with fit dependencies earns energy,
and a carrying capacity culls the weakest when the population overflows.

Two regimes:

- **Managed** — dead modules are pruned, fit modules spread.
- **Static** — nothing is pruned or spread; dead code is retained, sizes
  bloat, usage decays from neglect. The codebase most of us inherited.

Full rules: [SPEC.md](SPEC.md) (RFC-style, explicitly not an IETF document).

## Benchmark (real core, `bench/results.json`)

60 generations, 60 starting modules, mean over 5 seeds
(42, 7, 123, 2024, 31337). Reproduce: `python3 bench/benchmark.py`.

| regime | dead fraction | modelled change cost | diversity (Shannon) | population |
|---|---:|---:|---:|---:|
| managed | **0.000** | **3,637** | **2.74** | 90 |
| static | 0.403 | 33,540 | 1.98 | 60 |

Managed evolution drives dead code to zero and modelled change cost to
about **one ninth** of static, while diversity rises as fit lineages
speciate. Honest reading: change cost is a stated model
(`total_size * (1 + dead_fraction) / diversity`), not a measured invoice;
the simulation shows the shape of the tradeoff, not your repo's future.

## Quickstart

```sh
git clone https://github.com/GeltraxGT/codebase-ecosystem.git
cd codebase-ecosystem
./bin/ecosystem demo     # managed vs static summary
./bin/ecosystem bench    # full benchmark, writes bench/results.json
python3 -m unittest discover -s tests -v
```

```python
from ecosystem import simulate
history = simulate(managed=True, generations=60, seed=42)
print(history[-1])  # dead_fraction, diversity, change_cost, ...
```

Python 3.10+, standard library only.

## Honest limits

- Simulation metaphor: fitness is a model of value, not a measurement.
  Real dead-code deletion needs proof (coverage, reachability, owners),
  not a starvation rule.
- Synthetic starting codebase; no real repository is read.
- Selection can entrench popular-but-wrong modules; diversity metrics
  surface that risk, they do not solve it.
- Single-population model; no migration between repos, no human intent.

## Future work

Real-repo ingestion (usage from coverage/imports), migration between
ecosystems, predator agents that hunt dead code, fitness from change
history, second implementation against SPEC.md.

MIT licence. Part of the crazy-concepts series: spec, working
implementation, honest benchmark — including the limits.
