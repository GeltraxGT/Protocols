# Aegis Protocol — CONTRACT (binding)

> **RESEARCH TOY — simulation only. Not cryptography. Do not use in production.**
> Sizes/costs for X25519 / ML-KEM / ML-DSA etc. are *modelled* from public
> known figures, clearly labelled. No real post-quantum implementation is
> claimed or shipped.

Modular next-gen handshake suite: negotiate cipher suites, hybrid
classical+post-quantum concept, downgrade protection, algorithm agility,
rotating suite schedules, transcript binding.

Owner confirmation (relay verbatim to workers): "I confirm you may go ahead in all ten crazy-slate-9 clones despite the execution-risk check: write and run code, PRs, merge, benchmarks, deploy Pages" (2026-12-13).

## Slices (separate clones, separate PRs, merge only after green CI 3.10+3.12)

### Slice A — core (`~/workspace/aegis-protocol-a`, branch `slice-a-core`)
Files: `aegis/__init__.py`, `aegis/core.py`, `tests/test_core.py`
- Suite registry: each suite = name, classical KEM, PQ KEM (or none),
  signature, AEAD, modelled keyshare/ciphertext/signature bytes,
  modelled handshake compute cost, security level label, quantum_resistant bool.
  Suites at least: `tls13-x25519` (baseline model), `aegis-hybrid-768`
  (X25519+ML-KEM-768), `aegis-hybrid-1024` (X25519+ML-KEM-1024),
  `aegis-pq-only-768`, `aegis-legacy-rsa` (weak, for downgrade demos).
  Modelled public figures (label as modelled): X25519 share 32B;
  ML-KEM-768 encapsulation key 1184B, ciphertext 1088B; ML-KEM-1024
  ek 1568B, ct 1568B; ML-DSA-65 signature 3309B, public key 1952B;
  Ed25519 sig 64B. State sources as "public known figures, modelled".
- `negotiate(client_suites, server_suites, policy)` -> chosen suite or
  refusal with reason. Policies: `prefer_strongest`, `prefer_hybrid`,
  `pq_required`, `interop` (allow classical). Never silently fall below
  policy floor.
- Transcript binding: `transcript_hash(messages)` SHA-256 over canonical
  encoding; `verify_transcript(client_view, server_view)` detects tampering.
- Downgrade attack sim: attacker strips strong suites from ClientHello;
  with transcript binding + policy floor it is detected/refused; without
  binding (ablation flag) it succeeds — counted, never hidden.
- Rotating suite schedule: `suite_for_epoch(epoch, schedule)` rotates
  preferred suite on a schedule (crypto agility drill); peers on adjacent
  epochs still negotiate (overlap window), peers too far apart refuse.
- Harvest-now-decrypt-later model: `hndl_risk(suite, secrecy_years,
  quantum_year)` -> exposed years estimate; classical-only recorded traffic
  exposed if quantum arrives before secrecy expires; hybrid/PQ not (model).
- `run_benchmark(seed=...)` -> dict: per suite handshake bytes (client+server),
  flights, modelled latency units, vs TLS1.3 baseline ratios; attack
  scenarios (downgrade with/without binding, suite stripping, epoch skew)
  success/detected counts over seeded trials; HNDL table. JSON-serialisable,
  deterministic for a seed.
- Tests cover: negotiation floors, refusal reasons, transcript tamper,
  downgrade detected vs ablation succeeds, rotation overlap/skew, HNDL,
  benchmark determinism/shape, hybrid bytes > classical (honest cost).

### Slice B — SPEC / threat model / bench / CLI (`~/workspace/aegis-protocol-b`, branch `slice-b-spec-bench`)
Files: `SPEC.md`, `THREAT_MODEL.md`, `WHY_NOT_YET.md`, `bench/bench.py`,
`bin/aegis` (executable), `tests/test_cli_bench.py`
- SPEC.md RFC-style, explicitly not IETF: modules (negotiation, hybrid KEM
  combiner concept, transcript binding, rotation/agility, policy floors),
  wire sketch, suite registry table with modelled figures labelled,
  downgrade protection, honest limits, RESEARCH TOY banner.
- THREAT_MODEL.md: downgrade, harvest-now-decrypt-later, implementation
  bugs / side channels, suite stripping, epoch skew, middleboxes breaking
  on large ClientHellos, algorithm breakage, what Aegis does NOT solve.
- WHY_NOT_YET.md: why the world is not using this tomorrow — PQ migration
  takes years, handshake size/latency (ML-KEM/ML-DSA bytes), fragmentation,
  standardisation status (ML-KEM FIPS 203, ML-DSA FIPS 204, hybrid TLS
  drafts), middlebox ossification, library/HSM support, cost of agility.
  No fabricated citations; general known facts only, labelled.
- `bench/bench.py`: imports core if present, writes `bench/results.json`;
  refuses (exit 2) rather than fabricates without core.
- `bin/aegis demo|bench|sim`: exit 0/2/1, bench refuses without core,
  demo/sim print negotiation + attack outcomes in words.
- Tests: CLI exit codes, bench refusal without core (mock/absence path),
  docs contain banner + modelled labelling.

### Slice C — demo (`~/workspace/aegis-protocol-c`, branch `slice-c-demo`)
Files: `web/index.html`, `web/aegis.js` (or inline), root `index.html`
redirect, `tests/test_demo.py`
- Demo: suite negotiation shield visualisation — client/server suite lists,
  negotiation animation, attacker toggle (strip strong suites) showing
  detected/refused vs ablation success, epoch rotation control, handshake
  byte bars per suite, counters/status in words (never colour alone),
  labelled in-browser simulation + RESEARCH TOY banner, loading state,
  keyboard + reduced-motion, zero external resources.
- Test: demo files exist, no external URLs, banner present.

## Integration (coordinator)
Real benchmark -> `bench/results.json`, screenshots/GIF from demo
(headless Chromium), README with real numbers + honest losses
(hybrid costs bytes/latency; PQ-only breaks interop; rotation adds skew
failures; modelled figures, not measurements), favicon if needed.
Verify fresh clone tests, CI green final main, Pages 200, exec bits 100755.
