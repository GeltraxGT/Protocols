# CONTRACT — Anchor Protocol (binding)

GeltraxGT only. Python stdlib only. No backdating, no credentials.
Author: GeltraxGT <88043201+GeltraxGT@users.noreply.github.com>.

## Slices
- A (core): `anchor/` package + `tests/test_core.py`. Seeded simulation:
  vessel at anchor: scope ratio (rode length / depth), holding force vs
  current+wind load, dragging detection (position drift beyond swinging
  circle), swinging circle radius, storm anchoring (extra scope / second
  anchor), consensus anchor points (multiple vessels agreeing a reference
  point / shared anchor watch). Policies: `anchor`, `anchor_storm`,
  `dynamic_positioning` (thrusters, energy cost), `drift` (no holding),
  ablation e.g. `anchor_short_scope`. Scenarios: calm, current, gusting,
  storm, shifting_current, crowded (swinging circles overlap).
  API: `run_benchmark(seeds=...) -> dict`, `run_demo() -> dict`, results
  JSON-serialisable, identical seeded traces across policies (trace digest).
  Metrics: RMS/max position error, drag events, energy, collisions/near-miss.
- B (spec/bench/cli): `SPEC.md` RFC-style explicitly not IETF; `bench/bench.py`
  writes `bench/results.json` from core (refuse, exit 2, if core absent —
  never fabricate); `bin/anchor` CLI demo|bench|sim exit 0/2/1; tests.
- C (demo): `index.html` + `web/` self-contained, zero external resources,
  canvas anchor scope/swinging circle/dragging, controls, counters in words,
  keyboard + reduced-motion, labelled simulation.

## Integration (coordinator)
Real benchmark, screenshots/GIF (headless Chromium local render), README
with honest losses, PRs merged only after green CI (3.10+3.12), fresh-clone
verify, Pages 200, exec bits 100755.
