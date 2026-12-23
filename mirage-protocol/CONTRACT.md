# Mirage Protocol — binding contract

> **RESEARCH TOY — NOT A SECURITY PRODUCT.** A simulation of deniability
> properties and why they largely fail in practice. Nothing here protects
> anyone. No instructions to evade law; ethics/limits discussed honestly.

Decoy / plausible-deniability communication: every ciphertext decrypts to an
innocent decoy under a duress key and the real message under the true key
(deniable-encryption concept), decoy volumes, traffic mirages.

## Core API (Slice A, `mirage/`)
- `run_simulation(policy, scenario, seed=42, ticks=...) -> dict` and
  `run_trace(...)` for the demo; identical seeded demand across policies.
- Policies: `plain` (plain E2E baseline), `deniable` (decoy volume),
  `deniable_mirage` (decoy volume + traffic mirages / cover traffic).
- Scenarios: `casual`, `coercion` (duress-key disclosure demanded),
  `forensic` (device imaged, decoy analysed), `long_term` (months of use,
  decoy must stay believable), `metadata_rich` (network observer).
- Model: container with real+decoy volumes (toy XOR-stream layering, clearly
  labelled not cryptography), decoy believability that decays unless the decoy
  is actively maintained, forensic detection probability rising with stale
  decoy / behavioural mismatch / metadata, cover-traffic overhead.
- Metrics (JSON-serialisable): `overhead_ratio` (bytes vs plain),
  `decoy_believability` (final + min), `detection_probability`,
  `metadata_leak` (0..1), `maintenance_cost` (decoy upkeep actions),
  `usability_cost`, `real_delivered`, `decoy_presented`.
- Deterministic per seed. Stdlib only.

## Slice B — SPEC.md + THREAT_MODEL.md + WHY_NOT_YET.md + bench + CLI
- SPEC.md RFC-style, explicitly not IETF, RESEARCH TOY banner: deniable
  container concept, decoy volumes, traffic mirages, believability decay.
- THREAT_MODEL.md: coercion, forensic analysis, decoy detection, metadata,
  behaviour; what deniability can/cannot claim; ethics and legal/social
  limits stated plainly.
- WHY_NOT_YET.md: usability (decoy maintenance burden), believability decay,
  metadata, legal/social limits, years of research needed.
- `bench/bench.py` -> `bench/results.json`, refuses (exit 2) without core.
- CLI `bin/mirage demo|bench|sim`, exit 0/2/1, exec bit 100755.

## Slice C — demo (`web/`, root index.html redirects)
- Mirage layers visualisation: container cross-section real vs decoy,
  duress-key reveal, believability decay over time, policy/scenario toggles
  on identical seeded trace, counters in words, RESEARCH TOY label prominent,
  keyboard + reduced-motion, zero external resources.

## Integration
Real benchmark numbers in README with honest losses, screenshots/GIF,
fresh-clone tests, CI green (3.10+3.12), Pages 200, exec-bit verified.
