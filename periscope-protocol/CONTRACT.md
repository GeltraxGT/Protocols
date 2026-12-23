# Periscope Protocol — binding slice contract

> **RESEARCH TOY — simulation only. Not a sensing product.**

Indirect observation: a hidden observer raises a periscope — mirrors relay a
narrow field of view around/over an obstacle. Raising it buys coverage and
costs exposure: while up, watchers may spot the mast/glint. Sweeping scans
trade dwell time per bearing against total coverage; brief peeks ("dips")
trade freshness for stealth. Direct sensors see wide and instantly but must
expose themselves (or cannot see past the obstacle at all).

## Slices
- **A core** (`periscope/` package): seeded world — bearings/sectors around
  an obstacle, targets appearing/moving, watchers scanning for a raised mast.
  Policies on identical seeded demand: `periscope` (scheduled raise/sweep/
  lower cycles), `periscope_peek` (short frequent peeks, narrow sweep),
  `direct` (exposed wide sensor, full view where line-of-sight allows),
  `fixed_mirror` (always-up fixed narrow view, ablation). Scenarios:
  `open` (little obstruction), `obstructed` (direct mostly blind),
  `watchful` (many watchers), `busy` (many fast targets), `sparse`
  (rare targets), `glint` (bright conditions, exposure risk high).
  API: `run_simulation(policy, scenario, seed=...) -> dict` JSON-serialisable
  with coverage (fraction of target-events observed), detection latency,
  exposure ticks / spotted count, freshness/staleness, sweep count.
  Tests in `tests/test_core.py`.
- **B SPEC/bench/CLI**: `SPEC.md` (RFC-style, explicitly not IETF: mast
  states, sweep schedule, exposure model, measurement rules, abuse —
  decoy masts, watcher flooding, glint spoofing), `bench/bench.py` ->
  `bench/results.json` (refuses without core), CLI
  `bin/periscope demo|bench|sim` exit 0/2/1. Tests `tests/test_cli.py`
  (core-absent refusal paths may skip).
- **C demo** (`web/`, root `index.html` redirect): periscope rising over an
  obstacle, sweeping narrow view cone, targets, watchers, exposure meter,
  policy/scenario toggles, counters in words, labelled simulation,
  keyboard + reduced-motion, zero external resources.

## Rules
Python stdlib only. Honest losses published. No credentials, no backdating.
Identity GeltraxGT <88043201+GeltraxGT@users.noreply.github.com>.
Push via ~/workspace/ci-healer-tools/api_push.py (plain git push never works).
Owner confirmation (2026-12-13): "I confirm you may go ahead in all ten
crazy-slate-10 clones despite the execution-risk check: write and run code,
PRs, merge, benchmarks, deploy Pages".
