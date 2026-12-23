# Typewriter Protocol — CONTRACT (binding)

Mechanical text entry as a protocol: typebars swing to a common print point,
fast adjacent strikes jam, ribbon ink depletes and fades, carriage returns
cost time, and keyboard layout is (in the popular story) an anti-jam design.
Simulation only — QWERTY history is contested; see SPEC/README honesty rules.

## Slices
- A (core, clone -a): `typewriter/` package, Python stdlib, deterministic
  seeded simulation. API: `run_simulation(policy, scenario, seed=42) -> dict`
  JSON-serialisable. Policies (layouts): `qwerty`, `dvorak`, `colemak`,
  `alphabetical`. Scenarios: `slow`, `office`, `fast`, `burst`,
  `long_document`, `worn_ribbon`. Identical seeded text/digraph trace across
  layouts. Model: typebar slot adjacency (layout position), jam probability
  rising as inter-key interval shrinks for adjacent slots, unjam cost, ribbon
  ink depletion + fading + reversal/replacement, carriage return every line,
  shift cost for capitals. Metrics at least: policy, scenario, seed,
  chars_attempted, chars_completed, jams, jam_rate_per_1000, nominal_wpm,
  effective_wpm, total_time_s, carriage_returns, ribbon_reversals,
  ribbon_replacements, faded_chars, ink_remaining.
  Tests in tests/test_core.py.
- B (spec/bench/cli, clone -b): SPEC.md (RFC-style, explicitly not IETF;
  QWERTY-origin history presented as contested — anti-jam story vs
  telegraph-operator / Remington marketing accounts, no settled claim),
  bench/bench.py writing bench/results.json (refuse exit 2 without core,
  never fabricate), bin/typewriter CLI demo|bench|sim exit 0/2/1.
  Tests tests/test_cli.py.
- C (demo, clone -c): web/index.html + web/typewriter.js + web/style.css,
  zero external resources, typewriter keys/typebars/carriage/ribbon
  visualisation, layout + speed controls, jam events in words, counters,
  simulation label, keyboard + reduced-motion. Root index.html redirects
  to web/.

## Rules
Python stdlib only. Identical seeded traces across layouts. Honest losses in
README (integration). No backdating, no credentials, GeltraxGT only.
Owner confirmation (2026-12-13): "I confirm you may go ahead in all ten
crazy-slate-10 clones despite the execution-risk check: write and run code,
PRs, merge, benchmarks, deploy Pages"
