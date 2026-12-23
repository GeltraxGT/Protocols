# Darkroom Protocol

> **RESEARCH TOY — simulation only. Not secure messaging. Do not use for real privacy.**

Rendezvous without a directory: two parties who already share a secret derive
the same rotating dead-drop for each epoch (`drop = HMAC(secret, epoch)`),
leave and pick up messages asynchronously, and never ask a server who anyone
is. Drops rotate on a schedule; hashcash-style postage plus rate caps defend
against spam flooding. An observer watches the drops and tries to link parties.

**Live demo:** https://geltraxgt.github.io/darkroom-protocol/
**Spec:** [SPEC.md](SPEC.md) · **Threat model:** [THREAT_MODEL.md](THREAT_MODEL.md) · **Why not yet:** [WHY_NOT_YET.md](WHY_NOT_YET.md)

![Demo](docs/screenshots/demo.png)
![Drops rotating](docs/screenshots/darkroom.gif)

## Benchmark (real run, `bench/results.json`, 3 policies × 6 scenarios × seeds 1–3, means)

Success / mean latency (ticks) / observer link accuracy / spam delivered:

| scenario | darkroom | darkroom, no postage | central directory |
|---|---|---|---|
| calm | 0.957 / 14.8 / **0.058** / 100 | 0.947 / 14.1 / 0.058 / 100 | **0.975 / 1.5** / 0.973 / 100 |
| fast rotation | 0.832 / 10.8 / 0.075 / 100 | 0.817 / 10.4 / 0.075 / 100 | **0.975 / 1.5** / 0.973 / 100 |
| clock skew | 0.860 / 16.9 / 0.058 / 100 | 0.870 / 16.2 / 0.058 / 100 | **0.975 / 1.5** / 0.973 / 100 |
| Sybil flood | **0.957** / 14.8 / 0.058 / **100** | 0.427 / 13.3 / 0.058 / 5000 | 0.965 / 1.5 / 0.973 / 250 |
| observer watch | 0.957 / 14.8 / **0.127** / 100 | 0.947 / 14.1 / 0.127 / 100 | **0.975 / 1.5** / 0.980 / 100 |
| predictor (leaked schedule) | 0.908 / 14.8 / 0.455 / 100 | 0.633 / 14.1 / 0.455 / 800 | **0.965 / 1.5** / 0.975 / 250 |

## Honest reading

- **The directory wins delivery and latency everywhere** (0.975 at 1.5 ticks
  vs 0.957 at 14.8 calm) — knowing identities and pushing notifications is
  simply better engineering. What it costs is linkability: observer accuracy
  0.97–0.98 vs darkroom 0.058 calm. That trade is the whole protocol.
- **Postage is load-bearing.** Without it, a Sybil flood collapses success to
  0.427 with all 5000 spam delivered; with postage, spam is capped at 100 and
  success holds at 0.957. Postage is still only a speed bump against a rich
  attacker — see THREAT_MODEL.md.
- **Rotation speed is a dial with costs both ways.** Fast rotation buys
  latency (10.8 vs 14.8) and slightly worse observer accuracy, but success
  falls to 0.832 and drops visited per message roughly doubles — parties miss
  each other in the dark.
- **Clock skew hurts only the darkroom** (0.860, 16.9 ticks); the directory is
  unaffected. Synchronised clocks are a hidden dependency.
- **A leaked schedule fragment breaks unlinkability** (observer 0.455, and
  targeted spam against the no-postage variant). One shared secret, no
  recovery story — compromise is total.
- **Bootstrap is unsolved.** Parties must already share a secret; this
  protocol does not solve discovery, first contact, or key exchange. That,
  plus abuse economics, is why nothing like this ships by default —
  WHY_NOT_YET.md.

## Run it

```bash
git clone https://github.com/GeltraxGT/darkroom-protocol.git
cd darkroom-protocol
./bin/darkroom demo     # one simulated rendezvous, in words
./bin/darkroom bench    # regenerates bench/results.json (54 runs)
python3 -m unittest discover -s tests -v
```

Python 3.10+, standard library only. MIT licence.

## Limits

Simulation with invented constants; the observer is a probability model, not
an adversary proof; postage/flood are compute-budget abstractions, not a real
store; no network, no real cryptography beyond HMAC derivation modelling, no
bootstrap. The demo mirrors the rules qualitatively — benchmark numbers come
from the Python core.
