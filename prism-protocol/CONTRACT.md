# Prism Protocol — CONTRACT (binding)

> **RESEARCH TOY — do not use in production.** Split-spectrum communication:
> a message is secret-shared across N channels; any k shares reconstruct,
> fewer than k reveal nothing (information-theoretically, for the Shamir core).
> No single channel/provider sees the whole message or complete metadata.

## Slices
- **A (core)** `prism/` package + `tests/test_core.py`
- **B (spec/bench/cli)** `SPEC.md`, `THREAT_MODEL.md`, `WHY_NOT_YET.md`,
  `bench/bench.py`, `bin/prism`, `tests/test_bench_cli.py`
- **C (demo)** `web/index.html`, `web/prism.js` (zero external resources)

## Core API (Slice A, exact)
- `prism.gf256`: `gf_mul(a,b)`, `gf_div(a,b)`, `gf_pow(a,p)` over GF(2^8),
  irreducible poly 0x11b, generator tables or log/exp; zero handling correct.
- `prism.shamir`: `Share` dataclass `(index:int, threshold:int, data:bytes)`;
  `split(secret:bytes, k:int, n:int, rng=None) -> list[Share]` (1<=k<=n<=255,
  indices 1..n, random coefficients from `secrets` unless rng supplied with
  `randbytes`/`getrandbits`); `combine(shares) -> bytes` raises ValueError on
  <threshold shares, duplicate indices, index 0, mismatched lengths/thresholds.
- Padding: `pad_to_bucket(data:bytes) -> bytes` prepends 4-byte BE length,
  pads with random/zero bytes to bucket in (64,256,1024,4096) (larger: next
  multiple of 4096); `unpad(padded) -> bytes` validates length.
  `split_message(msg,k,n,rng=None)`, `combine_message(shares) -> bytes`:
  all shares equal length, length reveals only bucket.
- `prism.sim`: `POLICIES = ("prism","prism_wide","single_e2e","replicated")`
  prism k=3,n=5; prism_wide k=5,n=9; single_e2e 1 channel full ciphertext;
  replicated full copy on 5 channels.
  `SCENARIOS = ("clean","lossy","outage","compromise_1","compromise_2",
  "colluding_k","metadata_observer")`
  `run_simulation(policy, scenario, trials=400, seed=42) -> dict` with keys:
  policy, scenario, trials, reconstruction_rate, compromise_rate,
  overhead_ratio (bytes sent / message bytes, message=200B bucket 256),
  mean_latency_ticks, metadata_exposure (0..1 fraction of complete
  sender+recipient+timing tuples any single observer obtains),
  shares_sent, shares_needed.
  Deterministic per seed. Channel loss: lossy p=0.25/channel, outage 2 of
  channels down (prism) / the channel down w.p. 0.4 (single). Compromise:
  attacker reads 1 / 2 / k channels respectively (single_e2e: its channel).
  Metadata: prism shares carry rotating pseudonyms, no recipient on share;
  single/replicated carry full routing header on every copy.
  Channel rotation: `rotate_channels(pool_size, n, epoch, seed=0) -> list[int]`
  deterministic, distinct, changes with epoch.
- `prism/__init__.py` re-exports Share, split, combine, split_message,
  combine_message, run_simulation, POLICIES, SCENARIOS. RESEARCH TOY banner
  in package docstring.

## Bench/CLI (Slice B)
- `bench/bench.py`: runs all policies x scenarios, seeds 42..46 averaged,
  writes `bench/results.json`; refuses (exit 2, no fabricated file) if core
  import fails. Also overhead table for message sizes 32/200/2000.
- `bin/prism demo|bench|sim` exit 0/2/1; demo prints split/reconstruct
  round-trip + k-1 failure; sim prints table. Exec bit 100755.
- SPEC.md RFC-style, explicitly not IETF: share format, padding buckets,
  channel rotation, metadata minimisation, reconstruction, failure modes.
- THREAT_MODEL.md: colluding channels (>=k), share theft over time
  (proactive refresh needed, not implemented), availability/DoS, traffic
  analysis/global observer, endpoint compromise, implementation pitfalls.
- WHY_NOT_YET.md: why not deployed: provider cooperation, latency,
  operational complexity, key management, standardisation years, vs
  Signal/MLS/TLS/MCP-style single-channel E2E honestly.

## Demo (Slice C)
Canvas/SVG prism splitting a beam into coloured shares travelling separate
channels to a receiver; controls: k, n, drop channels, compromise channels;
counters in words (reconstructed / attacker learns nothing / compromised);
labelled in-browser simulation, keyboard + reduced-motion, loading state.

## Rules
Python stdlib only. Tests unittest, CI 3.10+3.12. Honest losses in README
(integration). No credentials, no backdating. GeltraxGT only.
