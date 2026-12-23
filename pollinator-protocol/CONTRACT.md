# Pollinator Protocol — binding contract

Simulation, labelled everywhere. Python stdlib only. Identity GeltraxGT. No backdating, no credentials.

## Model
- Flowers = isolated services, each with a species (group), knowledge set, acceptance policy.
- Bees = agents with finite carrying capacity visiting flowers, picking up and depositing grains.
- Grains = context units: kind idea|config|contaminant, origin species, fitness 0..1, harmful flag.
- Cross-pollination: a grain accepted by a flower of a different species than its origin.
- Contamination: a harmful grain accepted; flower becomes contaminated (and may spread it).
- Policies: open (accept all), selective (own species always; foreign only if fitness>=0.7 and not harmful-known... harmful is not directly observable: selective rejects foreign grains whose fitness<0.7; contaminants may mimic high fitness), strict (own species only).
  NOTE honesty: harmful flag is ground truth for metrics; flowers decide on observable fitness/origin/kind only. Contaminants mimic fitness.
- Central registry baseline: flowers poll a registry; registry holds all grains submitted, distributes with per-tick bandwidth; poisoned registry spreads contaminant widely.

## Slice A — core (clone pollinator-protocol-a, branch slice-a-core)
pollinator/__init__.py, pollinator/core.py, pollinator/sim.py, tests/test_core.py, tests/test_sim.py
API:
- Grain(id:str, kind:str, origin:str, fitness:float, harmful:bool=False) frozen dataclass, validation.
- Flower(id:str, species:str, policy:str='selective', knowledge:set, contaminated:bool=False)
  .accepts(grain)->bool (observable fields only), .receive(grain)->str in {'accepted','rejected','contaminated','known'}
- Bee(id:str, capacity:int=3, load:list) .visit(flower, rng)->dict counts {picked, deposited, rejected, cross}
- Simulation(seed=42, n_flowers=60, n_species=4, n_bees=12, ticks=200, policy='selective', contaminant=True, registry=False)
  .run()->dict keys: policy, registry, seed, ticks, coverage (fraction flowers knowing the target beneficial grain), time_to_90 (int|None), contamination_rate, cross_pollinations, rejections, accepted, mean_knowledge
Deterministic per seed. Target beneficial grain starts at one flower; contaminant (if enabled) starts at another, mimicking high fitness.

## Slice B — SPEC + bench + CLI (clone -b, branch slice-b-spec-bench)
SPEC.md (RFC-style, explicitly not IETF: grain format, visit protocol, acceptance policies, contamination, registry comparison, abuse: poisoned bees/registry, mimicry, honest limits),
bench/benchmark.py + bench/results.json (generated at integration against merged core; if core absent, refuse exit 2, never fabricate),
bin/pollinator demo|bench exit 0/2/1, tests/test_bench_cli.py (skip core-dependent paths if absent).
Benchmark: policies open/selective/strict + registry, contaminant on/off, >=5 seeds: coverage, time_to_90, contamination_rate, cross_pollinations, rejections.

## Slice C — demo (clone -c, branch slice-c-demo)
web/index.html, web/pollinator.js, web/style.css (or inline), root index.html redirect to web/.
Bees moving between flowers (canvas), policy toggle open/selective/strict/registry, contaminant toggle, counters in words (coverage %, contamination %, cross-pollinations, rejections), honest simulation label, loading state, keyboard + prefers-reduced-motion, zero external resources. tests/test_demo.py static checks.

## Integration (coordinator)
Merge PRs only after green CI (3.10+3.12). Real benchmark numbers in README with honest losses, screenshots/GIF headless Chromium unique port + ffmpeg, fresh-clone verification, Pages 200, exec-bit fix if needed.
