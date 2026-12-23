# Prism Protocol

> **RESEARCH TOY — do not use in production.** Unaudited simulation and
> textbook secret sharing. For real messaging use Signal / MLS / TLS.

**Split-spectrum communication:** a message is secret-shared across N
independent channels — any **k of n** shares reconstruct it, fewer than k
reveal *nothing* about the content (Shamir over GF(256), information-theoretic
for the core). No single channel or provider sees the whole message, and
shares carry rotating pseudonyms with no recipient, so no single observer
gets a complete sender + recipient + timing tuple. Channels rotate per epoch;
shares are padded to size buckets so length leaks only the bucket.

![Demo](docs/screenshots/demo.png)
![Prism splitting shares](docs/screenshots/prism.gif)

**Live demo:** https://geltraxgt.github.io/prism-protocol/ ·
**Spec:** [SPEC.md](SPEC.md) · **Threat model:** [THREAT_MODEL.md](THREAT_MODEL.md) ·
**Why not yet:** [WHY_NOT_YET.md](WHY_NOT_YET.md)

## Benchmark (real run, `bench/results.json`, seeds 42–46, 400 trials each)

Reconstruction / compromise rate; 200-byte message:

| scenario | prism k=3,n=5 | prism_wide k=5,n=9 | single E2E | replicated ×5 |
|---|---:|---:|---:|---:|
| clean | 1.000 / 0 | 1.000 / 0 | 1.000 / 0 | 1.000 / 0 |
| lossy (p=0.25/channel) | 0.898 / 0 | **0.946** / 0 | 0.743 / 0 | **0.999** / 0 |
| outage | **1.000** / 0 | **1.000** / 0 | 0.601 / 0 | **1.000** / 0 |
| compromise 1 channel | 1.000 / **0** | 1.000 / **0** | 1.000 / **1.000** | 1.000 / **1.000** |
| compromise 2 channels | 1.000 / **0** | 1.000 / **0** | 1.000 / 1.000 | 1.000 / 1.000 |
| colluding k channels | 1.000 / **1.000** | 1.000 / **1.000** | 1.000 / 1.000 | 1.000 / 1.000 |
| metadata exposure | **0.000** | **0.000** | 1.000 | 1.000 |
| overhead (bytes sent / msg) | 6.40× | 11.52× | 1.00×* | 5.00× |
| latency, clean (ticks) | 2.99 | 2.95 | 3.00 | **1.43** |

\* simulation baseline is unpadded; measured padded single-channel is 1.28×
at 200 B (see overhead table in `bench/results.json`: prism 10.0× at 32 B,
6.4× at 200 B, 10.24× at 2000 B — padding buckets dominate small messages).

## Honest reading

- **The win is compromise containment:** reading 1–2 channels yields exactly
  nothing against prism and everything against single-channel E2E or
  replication. Metadata exposure drops to zero *in this model* (no complete
  tuple on any share).
- **The cliff is collusion:** at k colluding channels compromise is total —
  threshold schemes fail all at once, not gradually. Share theft accumulated
  over time reaches k too; proactive refresh is required and **not
  implemented**.
- **Overhead is brutal:** 6.4–11.5× bytes, worse for small messages.
  Replication is more available under loss (0.999 vs 0.898) and faster —
  prism buys secrecy, not reliability.
- **Availability is attackable:** dropping n−k+1 channels blocks delivery.
- A global traffic-analysis observer, endpoint compromise, and provider
  independence in practice are all unsolved — see THREAT_MODEL.md.
- Why nobody ships this: cooperating independent providers, latency,
  operational complexity, key management, and years of standardisation —
  see WHY_NOT_YET.md.

## Run

```sh
./bin/prism demo   # split / reconstruct round-trip, k-1 failure
./bin/prism bench  # writes bench/results.json
./bin/prism sim    # table only
python3 -m unittest discover -s tests -v
```

Python standard library only. MIT licence.
