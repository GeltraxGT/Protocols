# Abacus Protocol

Bead arithmetic as **visible state** — registers you can see, carry
propagation rod by rod, soroban techniques, and error detection by bead
position. A research toy / simulation: what does computation buy when every
intermediate state is inspectable, and what does it cost?

**Live demo:** https://geltraxgt.github.io/abacus-protocol/ ·
**Spec:** [SPEC.md](SPEC.md) (RFC-style, explicitly not IETF) ·
**Contract:** [CONTRACT.md](CONTRACT.md)

![Demo](docs/screenshots/demo.png)
![Slip and check](docs/screenshots/abacus.gif)

## Design

- **Soroban rods** (1 heaven bead = 5, 4 earth beads = 1) hold canonical
  digits; **suanpan rods** (2 + 5) hold redundant representations, so a
  slipped bead can land in a non-canonical state that `check()` catches by
  position alone. A soroban slip lands in a valid digit and is position-silent.
- `Abacus.set_value/value/add/subtract/multiply` return traces (bead moves,
  carries/borrows, rod states). Overflow/negative raise, state unchanged.
- Policies on identical seeded workloads: `soroban`, `suanpan` (position
  check + redo correction), `register` (invisible 32-bit register machine,
  bit-flip faults, no visible intermediate state — premise stated in code).

## Benchmark (real run, `bench/results.json`, seeds 42–46, 24 tasks/scenario/seed)

Mean ticks / correct of 24 / undetected errors:

| scenario | soroban | suanpan | register |
|---|---:|---:|---:|
| addition_chain | 97.8 / 24 / 0 | 137.0 / 24 / 0 | **9.0 / 24 / 0** |
| multiplication | 31.1 / 24 / 0 | 34.1 / 24 / 0 | **4.0 / 24 / 0** |
| noisy_operator | 98.0 / 0.4 / 57.2 | 143.6 / 1.6 / 50.2 | 9.0 / 0.2 / 57.2 |
| audit | 268.1 / 24 / 0.4 | 323.5 / 24 / 0.4 | **13.0 / 3 / 48.8** |
| large_numbers | 131.0 / 24 / 0 | 163.0 / 24 / 0 | **5.5 / 24 / 0** |

Honest reading: **the register machine wins throughput everywhere, by
8–24×** — visible state is expensive. What beads buy is audit: checkpoint
re-reading catches faults the invisible register cannot (audit error rate
0 vs 0.875), at ~20× the tick cost. Suanpan redundancy catches some slips
soroban misses (7.0 of 57.2 in noisy_operator) — partial, not magic — and
pays check ticks on every operation, even clean ones. A 30% slip rate is
brutal for everyone; no representation saves an operator who fumbles a
third of moves. Canonical-but-wrong states pass position checks: legality
is not correctness.

## Run

```sh
./bin/abacus demo
./bin/abacus bench     # writes bench/results.json, refuses without core
./bin/abacus sim soroban audit 42
python3 -m unittest discover -s tests
```

## Honest limits

Simulation with invented tick costs and fault rates; bead moves are a
simplified lower bound (beads changing position), not technique-specific
finger moves; register baseline is a model with stated premises, not
measured hardware; demo mirrors the idea in-browser, bench numbers are
authoritative. Nothing here beats a CPU at arithmetic — the question it
measures is what inspectability is worth.

MIT licence.
