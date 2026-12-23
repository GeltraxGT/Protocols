# Abacus Protocol — binding contract

Bead arithmetic as visible state: registers you can see, carry propagation,
soroban techniques, error detection by bead position. Research toy/simulation.

## Slice A — core (`abacus/` package, stdlib only)
- `abacus/core.py`: rod model. Soroban rod: 1 heaven bead (5) + 4 earth beads.
  Suanpan rod: 2 heaven + 5 earth (redundant representations).
  `Abacus(rods, style="soroban"|"suanpan")` with `set_value(int)`, `value()`,
  `add(int) -> trace`, `subtract(int) -> trace`, `multiply(int) -> trace`
  (repeated/partial-product, trace counts bead moves + carries).
  Trace: dict with moves, carries, steps (list of rod states or descriptions).
  Invalid/non-canonical bead states detectable: `check() -> list[str]` issues
  (e.g. earth=5 on soroban impossible state injected, non-canonical suanpan
  representation, heaven+earth > 9 without carry).
  Slip injection for simulation: a bead moves unintentionally.
- `abacus/sim.py`: `simulate(policy, scenario, seed=42) -> dict` metrics and
  `run_benchmark(seeds=(42,43,44,45,46)) -> dict` with keys
  policies/scenarios/results (nested dict policy->scenario->metric means).
  Policies: `soroban` (visible, canonical), `suanpan` (visible redundant +
  position check), `register` (invisible binary register machine model).
  Scenarios: `addition_chain`, `multiplication`, `noisy_operator`,
  `audit`, `large_numbers`. Identical seeded workload per policy.
  Metrics: completed, correct, undetected_errors, detected_errors,
  mean_ops (bead moves or register ops), mean_ticks, error_rate.
  Honest expectation: register wins throughput; visible beads win audit/
  error detection; suanpan check catches slips soroban misses, at moves cost.
- Tests in `tests/test_core.py` (unittest): arithmetic correctness vs Python
  int, carry propagation, check() detection, slip, benchmark shape.

## Slice B — SPEC + bench + CLI
- `SPEC.md` RFC-style, explicitly not IETF: rod encoding, operations, carry
  rules, error detection by position, measurement rules, abuse/failure
  (bead slip, misread, carry omission), honest limits.
- `bench/bench.py`: runs core `run_benchmark`, writes `bench/results.json`;
  refuses (exit 2) rather than fabricates if core absent.
- `bin/abacus` executable: `demo|bench|sim`, exit 0/2/1.
- Tests `tests/test_cli.py` incl. core-absent refusal path where feasible.

## Slice C — web demo (`web/`, root index.html redirects to web/)
- Animated abacus beads, add/multiply controls, slip injection + check,
  register-machine comparison counters in words, labelled in-browser
  simulation, keyboard + reduced-motion, zero external resources.
- `tests/test_web.py`: static checks (files exist, no external URLs).

## Integration (coordinator)
Real benchmark into README with honest losses, screenshots/GIF, favicon,
exec-bit verify, fresh-clone tests, CI green, Pages 200.
