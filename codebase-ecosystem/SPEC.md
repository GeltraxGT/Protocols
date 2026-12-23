# Codebase Ecosystem — Specification

```
Title:    Codebase Ecosystem: modules as organisms under selection pressure
Status:   Experimental simulation specification
Version:  1.0 (Slice B)
Repo:     GeltraxGT/codebase-ecosystem
Licence:  MIT
```

> This document is written in an RFC-like style for structure and precision.
> It is **not** an IETF RFC, was not produced by any standards body, and
> carries no normative authority outside this repository. Words such as
> "must" and "should" below describe what this project's own implementation
> is expected to do (see `CONTRACT.md`), not obligations on anyone else.

## Abstract

A codebase is modelled as an ecosystem. Each module is an organism with a
species, a size, a usage level, and a quality level. Modules gain or lose
energy according to their fitness; unfit modules starve, fit modules
reproduce variants of themselves, related modules cooperate through their
dependencies, and the whole population is bounded by a carrying capacity.
Two regimes are compared: a *managed* ecosystem, where dead modules are
pruned and useful ones spread, and a *static* ecosystem, where nothing is
pruned or spread and dead code accumulates. Ecosystem health is reported
through a small set of metrics, of which the headline ones are the dead
fraction, species diversity, population, and a modelled change cost.

This is a simulation metaphor. Section 11 states its limits plainly; read
it before quoting any number this project produces.

## 1. Introduction

Real codebases accumulate dead code: modules nobody calls, experiments
nobody deleted, abstractions whose last user was removed years ago. Dead
code is not free — it is read, searched, compiled, reviewed, and feared.
Meanwhile genuinely useful modules tend to be copied, generalised, and
reused. The ecosystem model turns those two observations into dynamics
that can be run, measured, and compared across management regimes.

The model is deliberately small. It has one organism type, one fitness
function, one energy rule, and a handful of population rules. The point is
not biological realism; it is to make the managed-vs-static contrast
concrete and falsifiable within the model.

## 2. Terminology

- **Module** — one organism; roughly, one file or cohesive unit of code.
- **Species** — a category of module (for example a UI component, a data
  layer, a utility). Species identity is a label; diversity is measured
  over species.
- **Generation** — one discrete step of the simulation.
- **Fitness** — a modelled score in `[0, 1]`-ish range combining usage,
  quality, and size (Section 4).
- **Energy** — a module's reserve. Energy at or below zero means death by
  starvation (in the managed regime; see Section 5).
- **Dead module** — an alive-or-retained module whose usage is below the
  dead threshold (usage < 0.05). "Dead" here is a usage statement, not a
  proof of unreachability (Section 11).
- **Carrying capacity** — an upper bound on population; above it,
  competition culls the least fit (Section 8).
- **Managed / static** — the two regimes compared throughout (Section 9).

## 3. Organism model

Each module carries:

| Field     | Type          | Meaning                                             |
|-----------|---------------|-----------------------------------------------------|
| `name`    | `str`         | Unique-ish identifier.                              |
| `species` | `str`         | Category label used for diversity.                  |
| `size`    | `int`         | Size in lines of code (LOC). Larger is costlier.    |
| `usage`   | `float` 0..1  | How much the rest of the system uses this module.   |
| `quality` | `float` 0..1  | How good the module is when used.                   |
| `age`     | `int`         | Generations survived.                               |
| `energy`  | `float`       | Reserve; starts at 1.0, death at `<= 0`.            |
| `alive`   | `bool`        | Whether the module is still part of the living set. |
| `deps`    | `tuple[str]`  | Names of modules this one depends on.               |

A synthetic codebase is produced by `generate(n=60, seed=42)`: a
deterministic population across several species, including some modules
that start out effectively dead (usage near zero). Determinism is a hard
requirement of the whole project: the same seed must always produce the
same population and the same simulation history, so that benchmark results
are reproducible and diffs are meaningful.

## 4. Fitness

Fitness combines the three things the model believes about a module:

```
fitness(m) ∝ usage(m) × quality(m), scaled down as size(m) grows
```

Properties the implementation must preserve (the exact size-scaling
constant lives in `ecosystem/model.py` and is documented there):

1. **Dead code has ~zero fitness.** If usage is near zero, fitness is near
   zero regardless of quality. Beautiful code nobody calls does not spread.
2. **Quality only counts through usage.** A heavily used, mediocre module
   outranks a pristine, unused one — an uncomfortable but honest reflection
   of how reuse actually happens.
3. **Size is a drag, not a veto.** Larger modules are penalised (they cost
   more to understand, change, and copy), but a large, heavily used,
   high-quality module can still be among the fittest.
4. **Fitness is a model, not a measurement.** It is computed from three
   numbers the simulation invented. It is not observed value, revenue,
   correctness, or user benefit (Section 11).

## 5. Energy and starvation

Each generation, every living module ages by one and its energy moves
according to its fitness: fit modules gain energy, unfit modules lose it.
The intended shape is a threshold dynamic — above some fitness a module
more than pays its upkeep; below it, the module slowly starves. A module
whose energy reaches zero or below dies (`alive = False`).

Starvation is intentionally gradual. A module that becomes unused does not
vanish instantly; it lingers for some generations, which is exactly the
period during which, in a real codebase, someone might still notice and
either revive or delete it. In the managed regime, dead modules are pruned
from the population. In the static regime they are retained and counted
(Section 9) — the model's version of "we never delete anything".

## 6. Reproduction, mutation, and speciation

In the managed regime, high-fitness modules reproduce: an offspring variant
appears, inheriting the parent's species and roughly its character, with
small random mutations to usage, quality, and size. This models a useful
pattern being copied and adapted elsewhere in the codebase.

- **Mutation** is small by default: offspring resemble parents, with noise.
  Mutations are drawn from the simulation's seeded RNG, so runs are
  reproducible.
- **Speciation** occurs when a mutation is large: the offspring is assigned
  a new species name, modelling a copied pattern that diverged into a
  recognisably different kind of component. Speciation is what can raise
  diversity over time in a managed ecosystem rather than collapsing it to a
  single winning species.
- Reproduction is not immortality for the parent: parents keep ageing and
  must keep earning energy. A once-great module whose usage fades will
  starve like any other.

## 7. Cooperation

Modules do not live alone; they depend on each other. A module whose
dependencies are alive and fit gains a cooperation bonus to its energy.
The intent is to model the real effect that a healthy dependency graph
supports its dependents: if everything you build on is maintained and
used, you are cheaper to keep alive than an identical module standing on
rotting foundations.

Cooperation is a bonus, not a rescue: it cannot make a zero-usage module
fit, because fitness is gated by usage first (Section 4). It also creates
a cascade risk the model makes visible — when a widely-depended-upon
module dies, its dependents lose their bonus in the same generation.

## 8. Carrying capacity and competition

An ecosystem may be given a carrying capacity: a maximum sustainable
population. When the population exceeds it, competition culls the
lowest-fitness modules until the population is back within bounds
("respected-ish": reproduction within a generation may briefly overshoot
before culling applies).

Carrying capacity models finite maintainer attention. A team can only
keep so many modules alive in their heads; beyond that, something gets
neglected — the model just makes the neglect explicit and fitness-ordered
instead of random. The capacity value is a modelling choice, not a
discovered constant of nature (Section 11).

## 9. Managed vs static

The central comparison of the project:

| Aspect             | Managed (`managed=True`)              | Static (`managed=False`)               |
|--------------------|---------------------------------------|----------------------------------------|
| Pruning            | Starved/dead modules removed          | Nothing removed; dead code retained    |
| Reproduction       | Fit modules spread variants           | No spreading                           |
| Dead fraction      | Expected to fall over generations     | Expected to accumulate                 |
| Size drift         | Bounded by pruning + competition      | Sizes drift upward                     |
| Diversity          | Can rise via speciation               | Expected to stagnate or fall           |
| Change cost        | Expected to fall or hold              | Expected to rise with dead weight      |

"Expected" is doing real work in that table: these are the hypotheses the
benchmark (Section 10) tests within the model, over multiple seeds. If a
run contradicts them, the run is the result and the table is wrong — the
benchmark must report what happened, not what the spec hoped.

`simulate(managed=True, generations=60, seed=42, n=60)` runs one ecosystem
and returns the metrics history per generation, including generation 0, so
initial conditions are always visible next to outcomes.

## 10. Health metrics and benchmark protocol

`metrics()` reports, per generation:

- `population` — number of modules in the population (in the static
  regime this includes retained dead modules).
- `dead_fraction` — fraction of the population with usage < 0.05. In the
  static regime, retained dead modules count; that is the point.
- `diversity` — Shannon entropy over species proportions. Zero means a
  single species; higher means a more even mix. Diversity is reported, not
  worshipped: a codebase of one species may be exactly right for its job.
- `total_size` — summed LOC of the population.
- `mean_fitness` — mean fitness over the population.
- `change_cost` — a modelled proxy, defined as:

  ```
  change_cost = total_size × (1 + dead_fraction) / max(diversity, 0.1)
  ```

  Read it as: bigger codebases cost more to change, dead code inflates
  that cost, and a diverse (well-factored) ecosystem offsets some of it.
  The formula is a modelling decision, documented here so it can be argued
  with; it is not fitted to any real repository's data.
- `generation` — the generation index these metrics describe.

**Benchmark protocol** (`bench/benchmark.py`): run both regimes over the
same set of seeds with the same generation count and initial population
size; record each run's final `dead_fraction`, `change_cost`, `diversity`,
and `population`; report per-seed finals and their means; write
`bench/results.json`; print a table. The benchmark is deterministic: same
code, same seeds, same results file, byte for byte.

**Engine honesty:** the benchmark imports the real core
(`ecosystem.simulate`). If — and only if — the core is absent (for example
while slices are developed in parallel), it falls back to a small
deterministic stub that mimics the metrics interface, and `results.json`
records `"engine": "stub"` instead of `"engine": "real"`. Stub numbers are
placeholders for plumbing, never findings. Integration regenerates
`results.json` against the real core before any number is quoted as a
result.

## 11. Honest limits

1. **The metaphor has bounds.** Modules do not eat, mate, or die in any
   literal sense. Selection pressure here is a story told about usage and
   maintenance attention; it explains nothing by itself.
2. **Fitness is a model, not measured value.** Usage × quality ÷ size is
   an opinion encoded as arithmetic. Real value includes correctness,
   security, accessibility, legal obligation, and the one customer who
   needs the weird feature — none of which are in the model.
3. **Deleting "dead" code in reality needs proof.** Usage below a
   threshold in a simulation is not evidence about a real module. Real
   deletion requires reachability analysis and care about dynamic
   dispatch, reflection, plugins, public APIs, generated code, feature
   flags, cron jobs, and the code path that only runs during an incident.
   This project must never be cited as justification for deleting code
   without that proof.
4. **Synthetic initial conditions.** `generate()` invents a codebase. Its
   species mix, dead fraction, and dependency graph are choices, and
   different choices can change outcomes. Multi-seed runs reduce, but do
   not eliminate, this sensitivity.
5. **No semantics.** The model knows nothing about what code does. Two
   modules with identical numbers are identical to the ecosystem even if
   one is a payment path and the other is a screensaver.
6. **Goodhart risk.** Optimising a real codebase for these metrics
   (diversity up, dead fraction down) can be gamed and can actively harm
   it — splitting modules to raise diversity, or deleting rarely-used but
   critical code to lower the dead fraction.
7. **Parameters are chosen, not measured.** Starvation rates, mutation
   sizes, speciation thresholds, and carrying capacity are dials. The
   benchmark compares regimes under one dial setting; it does not
   establish that the dials match any real team.

## 12. Security considerations

The simulation is local, deterministic, standard-library-only Python over
synthetic data. It reads no credentials, makes no network calls, and
executes no code from the modules it models — modules are data, never
programs. The main security-relevant risk is social, not technical:
someone using "the ecosystem said it was dead" to justify an unreviewed
deletion. Section 11.3 exists to refuse that use.

## 13. References

- Shannon, C. E. (1948). "A Mathematical Theory of Communication."
  (Source of the diversity measure in Section 10.)
- `CONTRACT.md` in this repository — the binding slice contract this
  specification implements.
- `ecosystem/model.py` — authoritative implementation of the fitness
  formula's exact constants and the per-generation update order.

## Appendix A. CLI

```
bin/ecosystem demo    # short managed-vs-static summary
bin/ecosystem bench   # full benchmark; writes bench/results.json, prints table
```

Exit codes: `0` success, `2` usage error (unknown or missing command),
`1` runtime failure.
