# CONTRACT — Codebase Ecosystem (binding for all slices)

Repo: GeltraxGT/codebase-ecosystem. Python stdlib only. MIT.
Owner confirmation: "I confirm you may go ahead in all ten crazy-slate-3 clones despite the execution-risk check: write and run code, PRs, merge, benchmarks, deploy Pages" (2026-12-12).

## Slice A — core (`ecosystem/` package + `tests/test_core.py`)
- `ecosystem/model.py`:
  - `@dataclass Module`: name:str, species:str, size:int (LOC), usage:float 0..1, quality:float 0..1, age:int=0, energy:float=1.0, alive:bool=True, deps:tuple[str,...]=()
  - `fitness(m) -> float`: usage*quality scaled down by size; dead code (usage~0) fitness ~0. Document formula.
  - `class Ecosystem`: `__init__(self, modules, seed=42, carrying_capacity=None, managed=True)`
    - `step() -> dict` one generation: ageing, energy gain/loss by fitness, starvation death (energy<=0), reproduction of high-fitness modules (offspring variant, mutation of usage/quality/size; speciation: new species name when mutation large), competition when population > carrying_capacity (lowest fitness culled), cooperation bonus: module whose deps are alive+fit gains energy.
    - Managed vs static: managed=True enables pruning of dead modules + spreading (reproduction) ; managed=False: no pruning/reproduction, dead code accumulates, sizes drift up.
    - `metrics() -> dict`: population, dead_fraction (alive modules with usage<0.05 / population; static counts retained dead), diversity (Shannon over species), total_size, mean_fitness, change_cost (modelled: total_size * (1+dead_fraction) / max(diversity,0.1) — document as model), generation.
  - `generate(n=60, seed=42) -> list[Module]`: deterministic synthetic codebase, several species, some dead modules.
  - `simulate(managed=True, generations=60, seed=42, n=60) -> list[dict]`: history of metrics per generation incl gen 0. Deterministic for same seed.
- `ecosystem/__init__.py` exports Module, Ecosystem, fitness, generate, simulate.
- Tests: determinism, dead starve under managed, static accumulates dead, reproduction/speciation occur, metrics keys/ranges, cooperation bonus, carrying capacity respected-ish.

## Slice B — SPEC + benchmark + CLI (`SPEC.md`, `bench/benchmark.py`, `bin/ecosystem`, `tests/test_bench.py`)
- SPEC.md RFC-style (not IETF): organism model, fitness, energy/starvation, reproduction/mutation/speciation, cooperation, carrying capacity, managed vs static, health metrics, honest limits (simulation metaphor; fitness is a model, not measured value; deleting "dead" code in reality needs proof).
- bench/benchmark.py: imports ecosystem.simulate (fallback stub ONLY if core absent during parallel dev; integration regenerates against real core — mark results.json "engine":"real"|"stub"), runs managed vs static over seeds, writes bench/results.json with final dead_fraction, change_cost, diversity, population; prints table. Deterministic.
- bin/ecosystem: `demo|bench`, exit 0/2/1. demo prints short managed-vs-static summary.
- Tests must pass without core? No: tests may import bench only; keep bench import-safe.

## Slice C — demo (`web/index.html`, `web/ecosystem.js`, `web/style.css`, `tests/test_demo.py`)
- Self-contained, zero external resources. Canvas ecosystem: modules as organisms (size=LOC, colour=species, dead grey), play/step/reset, managed/static toggle, generation counter, dead-fraction + diversity readouts in words, loading state, reduced-motion + keyboard support, honest "in-browser simulation" label.
- JS mirrors core rules in miniature (fitness, starvation, reproduction, speciation, pruning vs accumulation).
- tests/test_demo.py: files exist, no external URLs, key labels present.

## Rules
- Identity GeltraxGT <88043201+GeltraxGT@users.noreply.github.com>. Push branches via ~/workspace/ci-healer-tools/api_push.py <clone> <branch> codebase-ecosystem. Plain git push never works for GT.
- PR per slice, merge only after green CI (3.10+3.12). No backdating. Never credentials. Geltrax69 untouched.
- Integration (coordinator): merge all, regenerate bench vs real core, screenshots/GIF, README with real numbers, exec-bit fix if dropped, fresh-clone verify, Pages 200.
