# Aurora Protocol — CONTRACT (binding for slice workers)

Research toy / simulation. Geomagnetic storms degrade radio/GPS links;
aurora visibility is a visible (lagging, weather-dependent) signal of storm
intensity. Policies forecast storms and switch to degraded modes
(store-and-forward, lower rate, redundant paths, deferral) vs naive
always-full-rate transmission.

## Slice A — core simulation (clone aurora-protocol-a, branch slice-a-core)
Package `aurora/` (stdlib only):
- `aurora/core.py`: seeded storm process (quiet/building/storm/recovery
  regimes, Kp-like index 0-9), link model: packet success/latency for
  radio + GPS-fix availability degrading with Kp, aurora-visibility signal
  (noisy, cloud-obscured, lagging), forecast signal (lead time, false alarms).
- Policies on identical seeded traces: `naive` (always full rate, retry),
  `aurora_aware` (forecast + aurora signal -> degraded mode: lower rate,
  FEC/redundancy, store-and-forward deferral of bulk, priority traffic first),
  `oracle` (perfect storm knowledge, labelled upper bound),
  `aurora_only` ablation (visible signal only, no forecast).
- Scenarios: `quiet`, `moderate_storm`, `severe_storm`, `false_alarm`,
  `back_to_back`, `cloudy` (aurora signal obscured).
- Metrics JSON-serialisable: delivery_rate, priority_delivery, mean_latency,
  bytes_sent, retransmissions, gps_availability, degraded_ticks, false_degrades.
- `run_benchmark(seeds, scenarios) -> dict` deterministic; identical seeded
  demand/storm across policies (trace digest). Accounting explicit.
- Tests `tests/test_core.py`: determinism, storm degrades links, metrics keys,
  naive vs aware sanity, accounting.

## Slice B — SPEC/bench/CLI (clone -b, branch slice-b-spec)
- `SPEC.md` RFC-style, explicitly not IETF: storm/Kp model, link degradation,
  aurora signal semantics, forecast, degraded modes, measurement rules,
  abuse (signal spoofing, forecast gaming, priority inflation), honest
  limits (invented coupling constants; real space-weather forecasting is
  NOAA/SWPC territory; aurora is a lagging proxy, clouds hide it).
- `bench/bench.py` + `bench/results.json` generated ONLY by running real
  core at integration; bench refuses (exit 2) if core absent.
- `bin/aurora` CLI demo|bench|sim, exit 0/2/1, executable.
- `tests/test_cli.py` CLI refusal/args (skip core-dependent).

## Slice C — demo (clone -c, branch slice-c-demo)
- `web/index.html` + `web/aurora.js`: canvas aurora curtains over a horizon,
  Kp meter, radio/GPS link indicators degrading in storm, policy toggle
  naive vs aurora-aware, counters in words, labelled simulation,
  keyboard + prefers-reduced-motion, zero external resources, loading state.
- Root `index.html` redirect to `web/`.

## Rules
- GeltraxGT only. Identity GeltraxGT <88043201+GeltraxGT@users.noreply.github.com>.
- Push branch: python3 ~/workspace/ci-healer-tools/api_push.py <clone> <branch> aurora-protocol
  (plain git push does not work). Local main must match remote main.
- Open PR via GT API; merge ONLY after CI green (Python 3.10 + 3.12).
- No backdating, no credentials, honest losses in README (integration).
