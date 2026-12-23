# Bonsai Protocol — binding contract

Crazy slate 8. GeltraxGT only. Python stdlib only. Simulation, labelled
everywhere; numbers measure the mechanism, not real trees or real systems.

## Idea
Pruning as architecture: a service is kept small by deliberate pruning.
Feature pressure grows branches; wiring shapes growth toward an intended
form; repotting is migration to a new pot (platform) when roots bind;
seasons alternate growth and rest; root pruning cuts accumulated
dependencies. Baselines: `unpruned` (accept everything, never prune) and
`rewrite` (grow unpruned, then periodic big-bang rewrite).

## Slice A — core (`bonsai/core.py`, `bonsai/sim.py`, `bonsai/__init__.py`, `tests/test_core.py`)
- `POLICIES = ("bonsai", "unpruned", "rewrite")`
- `SCENARIOS`: dict name -> scenario dict with at least `steady_pressure`,
  `feature_flood`, `shifting_taste`, `maintenance_drought`, `legacy_debt`.
  Each defines ticks, arrival rate, value/size distributions, obsolescence
  rate, maintenance budget, initial size/branches. Deterministic per seed.
- `run_simulation(policy, scenario, seed=42) -> dict`; unknown policy or
  scenario raises ValueError.
- Identical seeded feature-request trace across policies for a given
  scenario+seed (generate trace up front, deep-copy per policy).
- Result keys: `policy`, `scenario`, `seed`, `ticks`, `final_size`,
  `peak_size`, `mean_size`, `final_health` (0..1), `min_health`,
  `delivered_value`, `rejected_value`, `pruned_value`, `pruned_count`,
  `maintenance_cost`, `pruning_cost`, `repot_count`, `rewrite_count`,
  `incidents`, `total_cost`, `cost_per_value`, `value_per_size`,
  `final_branches`, `history`.
- `history`: per tick dicts with `tick`, `season` ("growth"/"rest"),
  `size`, `branches`, `health`, `value` (cumulative delivered),
  `cost` (that tick), `pruned` (size pruned that tick), `root_bound` (0..1).
- Bonsai mechanics must include: target pot size with pruning of lowest
  value-density branches when over; wiring (cost paid, improves shape /
  reduces incident rate); repotting when root_bound crosses a threshold
  (migration cost + brief value dip, resets root_bound, slightly larger
  pot); root pruning (cuts dependency mass, small health dip then gain);
  seasons (rest ticks: growth slows, health recovers, pruning cheaper).
- Unpruned: accepts all, maintenance cost superlinear in size, health
  decays as size/complexity outgrow care. Rewrite: like unpruned until a
  size/health threshold, then rewrite (large cost, size and branches cut
  hard, some delivered value lost, health reset high).
- Feature branches age; under obsolescence their value density decays, so
  yesterday's feature becomes today's dead wood. Incidents scale with
  size and poor health/shape.
- No fabricated tuning: constants chosen and documented in code; honest
  losses expected (e.g. bonsai overhead in calm conditions, rejected /
  pruned value under flood, repotting downtime).
- Tests: determinism, identical-trace fairness, pruning keeps bonsai
  smaller than unpruned under flood, repotting occurs under root binding,
  rewrite resets size, unknown names raise, history length/keys, bounds
  (health/root_bound in 0..1, sizes >= 0).

## Slice B — SPEC + bench + CLI (`SPEC.md`, `bench/bench.py`, `bin/bonsai`, `tests/test_bench_cli.py`)
- `SPEC.md` RFC-style, explicitly not IETF: pruning protocol, wiring,
  repotting/migration, root pruning, seasons, measurement rules, abuse
  (feature stuffing, value lying to survive pruning, pruning as politics /
  deleting rivals' features, pot-size gaming), honest limits.
- `bench/bench.py`: all policies x scenarios x >=5 seeds via core, writes
  `bench/results.json` with per-scenario/policy means of the headline
  metrics. If core is absent, refuses (exit 2, clear message), writes
  nothing. Never fabricate.
- `bin/bonsai demo|bench|sim [--policy P] [--scenario S] [--seed N]`,
  exit 0 success / 2 usage-or-refusal / 1 error. Executable bit set.
- Tests pass without core present (refusal paths) and with it.

## Slice C — demo (`web/`, `index.html`, `tests/test_demo.py`)
- Self-contained `web/index.html` (+ sibling JS/CSS allowed), zero external
  resources. Bonsai canvas/SVG: trunk and branches grow under feature
  pressure, pruning cuts, wiring lines, pot and repotting, seasons cycle.
  Policy toggle bonsai/unpruned/rewrite on the same seeded trace, scenario
  buttons, counters in words (size, health, value, cost, pruned), status
  text not colour alone, loading state, keyboard + reduced-motion,
  honest "in-browser simulation" label.
- Root `index.html` redirects to `web/`. Favicon inline/data or file, no 404.
- Tests: files exist, no external URLs, label present, redirect present.

## Integration (coordinator)
Merge PRs only after green CI (Python 3.10+3.12). Real benchmark into
`bench/results.json`, screenshots/GIF via headless Chromium (unique port),
full README with honest losses, exec-bit fix if API push drops it, fresh-clone
verification, Pages 200. Real PRs/issues, no backdating, never credentials.
