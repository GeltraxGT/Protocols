# Sail Protocol — CONTRACT (binding for all slices)

Crazy slate 11. GeltraxGT only. Python stdlib only. No backdating, no credentials.
Research/simulation toy: invented polar/wind constants, not navigation advice.

## Idea
Wind routing: tacking against wind, points of sail, apparent wind, weather
routing — progress without a direct path. Benchmark sailing policies against
motoring/direct under seeded wind fields.

## Core API (slice A owns `sail/`, `tests/test_core.py`)
Package `sail` with `sail/__init__.py` exporting:
- `POLICIES = ("sail", "weather_routed", "motor", "direct_sail")`
- `SCENARIOS = ("headwind", "tailwind", "beam_wind", "shifting_wind", "calm", "storm", "variable_field")`
- `simulate(policy, scenario, seed) -> dict` deterministic; identical seeded
  wind field across policies for a (scenario, seed). Keys at least:
  policy, scenario, seed, arrived (bool), time (ticks, float), distance,
  mean_vmg, tacks (int), fuel, mean_speed, final_distance_to_target.
  Unknown policy/scenario raises ValueError.
- `run_benchmark(seeds=range(1,9)) -> dict` with keys: policies, scenarios,
  seeds (list), results: {scenario: {policy: {arrival_rate, mean_time,
  mean_distance, mean_vmg, mean_tacks, mean_fuel, mean_speed}}}.
  mean_time over arrived runs only (None if none arrived).
- `run_demo() -> dict` small deterministic summary incl. one headwind trace
  summary per policy.
- Boat polar: no-go zone ~45 degrees to true wind (speed ~0 head-to-wind),
  fastest near beam reach, slower on a run; apparent wind computed from
  true wind minus boat velocity and used/documented. Tack penalty: speed
  loss / time cost per tack, counted. `sail` = greedy VMG tacking with
  laylines; `weather_routed` = plans using forecast wind field (may take
  longer distance for better wind; forecast imperfect in shifting/variable);
  `motor` = direct course, constant speed, fuel burn, wind-independent
  (storm may slow it); `direct_sail` = aims straight at target under sail
  (ablation: stalls in no-go zone upwind).
- Wind fields seeded, spatially/temporally varying where scenario says so.
  Start (0,0), target upwind-ish course length ~100 units; tick cap so
  non-arrival is reported honestly, never infinite loop.

## Slice B owns `SPEC.md`, `bench/bench.py`, `bin/sail`, `tests/test_cli.py`
- SPEC.md RFC-style, explicitly not IETF: points of sail, polar, apparent
  wind, tacking/laylines, weather routing, measurement rules, abuse
  (forecast spoofing, polar lying, motor disguised as sail), honest limits,
  why motors won. Constants must match core (check at integration).
- `bin/sail demo|bench|sim [policy scenario seed]`, exit 0/2/1; bench
  writes/prints JSON, refuses (exit 2, clear message) rather than fabricate
  if core missing. Executable bit set. `bench/bench.py` runnable, writes
  `bench/results.json`.
- Tests must pass with core present; CLI refusal path tested by simulating
  missing core if feasible, else skip with reason.

## Slice C owns `web/index.html`, `index.html`, `tests/test_demo.py`
- Demo: canvas tacking sailboat, wind arrows, no-go zone shading, target,
  policy/scenario controls, counters in words (time, distance, tacks, VMG),
  labelled simulation, keyboard accessible, prefers-reduced-motion,
  zero external resources. Mirrors core rules qualitatively; bench is
  authoritative (say so on page). Root index.html redirects/links to web/.
- test_demo.py: static checks (files exist, no external URLs, controls/labels).

## Integration (coordinator)
Real benchmark run -> bench/results.json; README with honest losses +
screenshots/GIF; PRs merged only after green CI (3.10+3.12); fresh-clone
verification; Pages live 200; exec bits 100755 remote.
