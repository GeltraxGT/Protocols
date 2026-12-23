# Language Evolution

Agents evolve their own protocol language. Sender/receiver pairs invent codes
for meanings, successful codes spread and shorten, isolated communities form
dialects, and translation between dialects emerges through the meaning pivot.

**Live demo:** https://geltraxgt.github.io/language-evolution/ ·
**Spec:** [SPEC.md](SPEC.md) · **Contract:** [CONTRACT.md](CONTRACT.md)

![Demo — dialects diverged after 30 isolated generations](docs/screenshots/demo.png)
![Evolution over generations](docs/screenshots/evolution.gif)

Simulation / research toy. Programmatic agents, no LLM. Python stdlib only.
Toy meanings (24 colour–shape pairs); not a model of human language.

## How it works

1. **Invent.** A sender with no code for a meaning invents one (2–4 letters
   from `abcd`) and remembers it.
2. **Learn.** If the receiver guesses wrong, ostensive feedback reveals the
   intended meaning and the receiver learns the code — a stated assumption of
   the toy. On success, both keep the code.
3. **Shorten.** Frequent codes may shed their last letter when the short form
   is unambiguous, so successful codes get shorter.
4. **Inherit.** Each generation some agents are replaced by learners who copy
   a parent's lexicon imperfectly (fidelity 90%) and mutate a few codes.
5. **Diverge or converge.** Isolated communities drift into dialects; with
   cross-talk, codes leak across until languages converge. Translation pivots
   code → meaning → the other dialect's code.

Meanings are sampled Zipf-like. Everything is deterministic per seed.

## Benchmark (real run, `benchmarks/results.json`)

5 seeds (42–46), 40 generations, 2 communities × 12 agents, 24 meanings,
600 interactions/generation. Final-generation means:

| scenario | success | cross success | dialect distance | translation | coverage | mean code length | distinct codes/meaning |
|---|---:|---:|---:|---:|---:|---:|---:|
| evolved, isolated (cross 0) | 0.798 | n/a | **0.967** | 0.850 | 0.983 | 2.46 | 3.49 |
| evolved, mixing (cross 0.2) | 0.708 | 0.689 | 0.383 | 0.875 | 0.987 | 2.34 | 2.78 |
| fixed protocol | **1.000** | 1.000 | 0.000 | 1.000 | 1.000 | 3.00 | 1.00 |

Honest reading: a fixed, pre-agreed protocol is perfect — evolution never
beats it on success. What evolution buys is *no prior agreement* plus shorter
codes (2.34–2.46 vs 3.00 letters). Isolated communities diverge almost
completely (distance 0.967) while still translating at 0.850 through the
meaning pivot; mixing pulls dialects together (0.383) at a success cost while
codes compete. Success stays below 1.0 because turnover, imperfect
inheritance and mutation keep injecting noise — the language is always being
relearned. Reproduce: `python3 benchmarks/bench.py`.

## Quickstart

```bash
git clone https://github.com/GeltraxGT/language-evolution.git
cd language-evolution
./bin/langevo demo     # generation table + example dialect codes
./bin/langevo bench    # JSON scenario table
python3 -m unittest discover -s tests -v
```

## Layout

- `langevo/core.py` — invention, learning, interaction, dialect distance,
  translation, inheritance, efficiency metrics.
- `langevo/sim.py` — population simulation (isolated / mixing / fixed).
- `langevo/cli.py`, `bin/langevo` — demo and bench commands.
- `web/` — self-contained in-browser simulation mirroring the core rules.
- `SPEC.md` — RFC-style specification (explicitly not an IETF document).

## Honest limits

Toy meanings with no compositionality or grammar; ostensive feedback gives the
receiver the intended meaning for free, which real protocol bootstrapping does
not; single-word codes over a 4-letter alphabet; simulation only, parameters
chosen for legibility, not fitted to any real system. Dialect distance and
translation are measured on majority lexicons, which hide within-community
variation (distinct codes per meaning ≈ 2.8–3.5 shows it is real).

MIT. GeltraxGT only; no backdating, real PRs/issues.
