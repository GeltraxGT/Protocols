# Darkroom Protocol — binding slice contract

> **RESEARCH TOY — simulation only. Not secure messaging. Do not use for real privacy.**

Rendezvous without a directory: two parties sharing a secret derive rotating
dead-drop meeting points (HMAC-style derivation modelled with hashlib), leave
and pick up messages asynchronously, no server knows identities. Drops rotate
on a schedule; spam/flooding defence via proof-of-work-style postage + rate caps.

## Slices
- **A core** (`darkroom/` package): drop derivation from shared secret + epoch,
  rotation schedules (slow/medium/fast), async leave/pickup with expiry,
  clock-skew tolerance window, postage/rate-cap spam defence, observer model
  (watches drops, tries to link parties), central-directory baseline policy,
  Sybil flooding + rendezvous-prediction attack sims. API:
  `run_simulation(policy, scenario, seed=...) -> dict` JSON-serialisable with
  rendezvous success, latency ticks, observer link accuracy, spam delivered,
  drops visited. Policies: `darkroom`, `darkroom_no_postage` (ablation),
  `directory`. Scenarios: `calm`, `fast_rotation`, `clock_skew`,
  `sybil_flood`, `observer_watch`, `predictor` (leaked schedule fragment).
  Identical seeded demand across policies. Tests in `tests/test_core.py`.
- **B SPEC/bench/CLI**: `SPEC.md` (RFC-style, explicitly not IETF),
  `THREAT_MODEL.md` (rendezvous prediction, Sybil flooding, traffic analysis
  at drops, bootstrap/discovery problem), `WHY_NOT_YET.md` (discovery,
  abuse, years of hardening), `bench/bench.py` -> `bench/results.json`
  (refuses without core), CLI `bin/darkroom demo|bench|sim` exit 0/2/1.
  Tests `tests/test_cli.py` (core-absent refusal paths may skip).
- **C demo** (`web/`, root `index.html` redirect): darkroom visual, drops
  rotating, parties leaving/picking up, observer watching, policy/scenario
  toggles, counters in words, labelled simulation, keyboard + reduced-motion,
  zero external resources.

## Rules
Python stdlib only. Honest losses published. No credentials, no backdating.
Identity GeltraxGT <88043201+GeltraxGT@users.noreply.github.com>.
Push via ~/workspace/ci-healer-tools/api_push.py (plain git push never works).
