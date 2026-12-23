# Typewriter Protocol Specification

```
Typewriter Protocol                                      Slice B (spec)
Category: Informational — simulation toy, not a standard
Status:   Draft, written in RFC style. NOT an IETF document.
```

## Status of This Memo

This document is written in the style of an RFC for readability only. It is
**not** an IETF publication, it has no RFC number, it was not reviewed by any
standards body, and it must not be cited as one. It specifies a small
deterministic simulation of mechanical text entry: typebars, jams, ribbon
ink, carriage returns, and keyboard layouts. Nothing here describes a wire
protocol, and no interoperability is claimed or needed.

The key words MUST, MUST NOT, SHOULD, and MAY in this document are used in
their ordinary sense to state rules for this project (chiefly: do not
fabricate results, and do not present contested history as settled).

## Abstract

A mechanical typewriter turns keystrokes into print through moving parts
that can collide, consumables that deplete, and a carriage that must be
returned by hand. This specification defines a simulation model of those
mechanics, four keyboard layouts to compare under identical seeded input,
the metrics a run must report, and the measurement rules that keep layout
comparisons honest. It also records, without taking a position, that the
historical origin of the QWERTY layout is contested.

## 1. Introduction

Modern keyboards hide their mechanics. A typebar machine does not: every
character is a metal bar swinging to a common print point, ink comes from a
ribbon that fades, and the end of every line costs a carriage return. Speed
is therefore not just a property of the typist or the layout; it is a
property of the mechanism.

This project models that mechanism so that layout claims — "layout X is
faster", "layout Y jams less" — can be examined as statements about a
defined model with defined inputs, rather than as slogans. The simulation
is a toy. Its outputs are model outputs, not measurements of real machines
or real typists, and Section 9 states its limits plainly.

### 1.1. Scope

In scope: the simulation model (Section 3), the layouts (Section 4), the
scenarios (Section 5), metrics (Section 6), measurement rules (Section 7),
and abuse/gaming considerations (Section 8).

Out of scope: real typewriter engineering, human typing performance,
ergonomics or injury claims, and settling the history in Section 2.

## 2. Historical Note: QWERTY's Origin Is Contested

The origin of the QWERTY arrangement is **contested**, and this project
takes no position on it. At least three accounts circulate, and they do not
agree with each other:

1. **The popular anti-jam story.** In this account, commonly used letter
   pairs were deliberately separated on the keyboard so that their typebars
   would be less likely to clash and jam when struck in quick succession.
   This is the story most often repeated, which is not the same as it being
   established.

2. **The telegraph-operator account.** In this account, the arrangement
   reflects the needs of telegraph operators transcribing Morse code, for
   whom certain letter groupings (shaped by the code and by transcription
   habits) mattered more than typebar mechanics.

3. **The Remington marketing / standardisation account.** In this account,
   commercial considerations around the Remington machines — how the layout
   was presented, sold, taught, and then locked in by an installed base —
   explain its survival and spread better than any single design intent.

These accounts differ in what they claim the layout was *for*, and the
surviving evidence is argued over. Accordingly:

- Documentation for this project MUST present QWERTY's origin as contested
  and MUST NOT state any one account as settled fact.
- No citation is offered for any account here, deliberately: inventing or
  misremembering a citation would be worse than offering none. Readers who
  want the history should consult primary and scholarly sources directly.
- The simulation in this specification cannot settle the question. Showing
  that a layout jams more or less *in this model* says nothing about why
  anyone arranged keys in the nineteenth century, and MUST NOT be presented
  as historical evidence.

The anti-jam mechanism is modelled because it is mechanically interesting,
not because its historical role is proven.

## 3. Model

### 3.1. Overview

A run is a deterministic, seeded simulation. Given a policy (layout), a
scenario, and a seed, the core produces a text/digraph trace and replays it
through the mechanics below, accumulating time and events. The same seed
MUST produce the same trace for every layout (Section 7), so that layouts
are compared on identical input.

The core API is:

```
run_simulation(policy, scenario, seed=42) -> dict
```

returning a JSON-serialisable dict with at least the metrics in Section 6.

### 3.2. Typebars and slots

Each character key corresponds to a typebar with a slot position. In this
model, slot adjacency is derived from layout position: keys that sit near
each other in the layout are treated as having near-adjacent typebar slots,
and distant keys as distant slots. This is a simplification (Section 9):
on a real machine the order of typebars in the basket is a mechanical
choice, not simply a copy of the keyboard rows.

### 3.3. Jams

When two strikes land close together in time and their typebar slots are
adjacent (or near-adjacent), the bars can collide on the way to the print
point and jam. The model therefore requires:

- Jam probability rises as the inter-key interval shrinks.
- Jam probability is higher for adjacent slots than for distant slots at
  the same interval; sufficiently distant slots SHOULD be effectively
  jam-free at ordinary speeds.
- A jam is an event with a cost: the typist stops, frees the bars, and
  resumes. Each jam MUST add an unjam time cost to the run, and the
  characters involved MUST be accounted for honestly (attempted vs.
  completed, Section 6) rather than silently dropped or silently counted
  as printed.
- Randomness in jam outcomes MUST come from the run's seed, so a run is
  exactly reproducible.

The exact probability curve and unjam cost are implementation parameters.
An implementation MUST disclose them (in code and in any published results)
because, as Section 8 notes, tuning them can manufacture a layout result.

### 3.4. Ribbon ink, fading, reversal, replacement

Printing consumes ribbon ink. The model requires:

- Ink depletes with use, so later characters print lighter than earlier
  ones; characters printed below a legibility threshold count as
  `faded_chars`.
- A ribbon can be reversed to use its other half/track, restoring some
  usable ink at a small time cost (`ribbon_reversals`).
- When reversal no longer helps, the ribbon is replaced, restoring full
  ink at a larger time cost (`ribbon_replacements`).
- `ink_remaining` reports the state at the end of the run so that a layout
  cannot "win" by quietly spending ink another layout conserved — over
  identical input, ink spend should in fact be near-identical, and any
  divergence is a signal to investigate, not a result to celebrate.

The `worn_ribbon` scenario (Section 5) starts from a depleted ribbon so
that fading, reversal, and replacement behaviour is exercised rather than
theoretical.

### 3.5. Carriage returns and shift

- At the end of each line the carriage MUST be returned before typing
  continues, adding a carriage-return time cost and incrementing
  `carriage_returns`. Line length is an implementation parameter and MUST
  be disclosed; it affects all layouts equally on identical input.
- Capital letters cost extra: engaging shift (moving the carriage or the
  type basket) adds a shift time cost per capital. Scenarios with more
  capitals therefore run slower for every layout, and a comparison MUST
  NOT credit or blame a layout for capital frequency in the trace.

### 3.6. Time accounting

`total_time_s` is the sum of inter-key intervals plus all mechanical costs:
unjam time, carriage returns, shift, ribbon reversal, and ribbon
replacement. No cost may be charged twice, and no cost in Sections 3.3–3.5
may be omitted from the total while still being counted as an event.
Effective speed (Section 6) is computed from this total, which is what
makes jams and ribbon management visible in the headline number.

## 4. Layouts (Policies)

Four policies are defined. Rows below show letter positions only; exact
punctuation placement and row breaks for `alphabetical` are
implementation-defined and MUST be disclosed by the implementation.

### 4.1. `qwerty`

```
q w e r t y u i o p
 a s d f g h j k l
  z x c v b n m
```

### 4.2. `dvorak`

```
p y f g c r l
a o e u i d h t n s
 q j k x b m w v z
```

### 4.3. `colemak`

```
q w f p g j l u y
a r s t d h n e i o
 z x c v b k m
```

### 4.4. `alphabetical`

Letters in alphabetical order across the rows, left to right. This is the
naive baseline: easy to describe, with no design intent, included so that
"designed" layouts have to beat something other than each other.

### 4.5. What a layout changes — and what it does not

In this model a layout changes only slot adjacency: which letter pairs are
mechanically near each other, and therefore which digraphs are jam-prone at
speed. A layout does NOT change the trace, the scenario speed, ribbon
behaviour, line length, or shift cost. Any measured difference between
layouts is thus attributable to adjacency interacting with the digraphs in
the trace — nothing else. Claims beyond that (finger travel, home-row
comfort, learnability) are outside this model (Section 9).

## 5. Scenarios

Six scenarios are defined. A scenario fixes the typing-speed profile and
document character; the seed fixes the actual trace.

| Scenario        | Intent                                                        |
|-----------------|----------------------------------------------------------------|
| `slow`          | Deliberate typing; inter-key intervals large, jams rare.      |
| `office`        | Ordinary sustained typing; the default comparison scenario.   |
| `fast`          | Fast sustained typing; jam mechanics start to dominate.       |
| `burst`         | Uneven typing with fast bursts; short intervals in bursts.    |
| `long_document` | Length over speed; ribbon and carriage costs accumulate.      |
| `worn_ribbon`   | Starts with a depleted ribbon; fading/reversal/replacement.   |

Exact speeds, lengths, and capital frequencies are implementation
parameters and MUST be disclosed. A scenario MUST NOT be tuned per-layout:
the same scenario definition applies to every policy.

## 6. Metrics

Each run MUST report at least:

| Field                 | Meaning                                                     |
|-----------------------|-------------------------------------------------------------|
| `policy`              | Layout name (Section 4).                                    |
| `scenario`            | Scenario name (Section 5).                                  |
| `seed`                | Seed used; the run must be reproducible from it.            |
| `chars_attempted`     | Characters the trace asked the machine to print.            |
| `chars_completed`     | Characters actually printed (attempted minus jam losses).  |
| `jams`                | Number of jam events.                                       |
| `jam_rate_per_1000`   | `1000 * jams / chars_attempted` (0 if none attempted).      |
| `nominal_wpm`         | Scenario target speed before mechanical costs.              |
| `effective_wpm`       | `(chars_completed / 5) / (total_time_s / 60)`.              |
| `total_time_s`        | Total simulated time including all mechanical costs.        |
| `carriage_returns`    | Number of carriage returns.                                 |
| `ribbon_reversals`    | Number of ribbon reversals.                                 |
| `ribbon_replacements` | Number of ribbon replacements.                              |
| `faded_chars`         | Characters printed below the legibility threshold.          |
| `ink_remaining`       | Ribbon ink remaining at end of run.                         |

`nominal_wpm` describes the typist; `effective_wpm` describes the typist
plus the machine. The gap between them is the mechanical tax, and it is
the most interesting number in the table. Reporting nominal speed as if it
were achieved speed is a measurement violation (Section 7).

## 7. Measurement Rules

1. **Identical input.** For a given scenario and seed, every layout MUST
   receive the identical text/digraph trace. Comparing layouts on different
   text is comparing texts, not layouts.
2. **Report every cell.** A benchmark MUST run all layouts × all scenarios
   × its declared seeds and publish all of them, including cells where a
   favoured layout loses. `bench/bench.py` writes the full grid to
   `bench/results.json`.
3. **No fabricated results.** If the simulation core is absent, the
   benchmark and CLI MUST refuse (exit code 2) rather than emit invented,
   cached-from-elsewhere, or placeholder numbers. A missing result is
   honest; a plausible-looking invented one is not.
4. **Determinism.** Re-running with the same seed MUST reproduce the same
   metrics exactly. Any nondeterminism is a bug, not noise to average away.
5. **Disclose parameters.** Jam curve, unjam cost, line length, ribbon
   capacity/thresholds, shift cost, and scenario speeds MUST be disclosed
   alongside published results, since each can move the outcome.
6. **Definitions fixed.** `effective_wpm` and `jam_rate_per_1000` are as
   defined in Section 6. Redefining them per-layout or per-report is
   prohibited.
7. **Honest losses.** Summaries (including the README) MUST report where
   each layout loses, not only where it wins, and MUST NOT extrapolate
   model results into claims about real typists, real machines, health,
   or history.

## 8. Abuse and Gaming Considerations

Layout comparisons are unusually easy to game, historically and now. The
following are recognised attacks on this benchmark's honesty, with the
mitigation each rule above provides:

- **Layout advocacy by corpus selection.** Choosing text whose digraphs
  favour one layout's adjacency (or punish another's). Mitigated by fixed,
  seeded traces shared across layouts (Rule 1) and full-grid reporting
  (Rule 2) — but the choice of trace generator itself remains a judgement
  call and SHOULD be described in results.
- **Seed shopping.** Running many seeds and publishing the flattering one.
  Mitigated by declaring seeds in advance and publishing all of them
  (Rule 2).
- **Scenario tuning.** Picking a speed where one layout's advantage peaks
  (e.g. only `burst`, where jams dominate, or only `slow`, where nothing
  jams and all layouts tie). Mitigated by the fixed six-scenario grid.
- **Parameter tuning.** Adjusting the jam curve, adjacency radius, or unjam
  cost until a preferred layout wins. Mitigated by parameter disclosure
  (Rule 5); readers can then ask whether the conclusion survives other
  plausible parameters. A result that flips under small parameter changes
  SHOULD be reported as fragile.
- **Hiding mechanical costs.** Excluding unjam, carriage, shift, or ribbon
  time from `total_time_s`, or reporting `nominal_wpm` as achieved speed.
  Prohibited by Sections 3.6 and 6.
- **Trained-vs-untrained comparisons.** In the real world, comparing a
  practised user of one layout with a novice on another. This model has no
  learning curve at all (Section 9), so it can neither commit nor detect
  this fallacy — one more reason its results do not transfer to people.
- **Historical laundering.** Using simulation results to "prove" why QWERTY
  was designed as it was. Prohibited by Section 2.
- **Benchmark detection.** A core that special-cases benchmark seeds or
  scenarios. The core is a simulation, not a contestant; any seed- or
  scenario-specific behaviour beyond the disclosed model is a defect.

## 9. Honest Limits

- **Simulation only.** No real typewriter was measured and no real typist
  typed anything. Every number is a consequence of the model and its
  parameters.
- **Adjacency simplification.** Slot adjacency is derived from layout
  position (Section 3.2). Real typebar basket order, bar geometry, and
  print-point convergence are not modelled.
- **No human model.** Finger travel distance, home-row use, hand
  alternation, learning, fatigue, and error correction are absent. Layouts
  designed for those things (notably Dvorak and Colemak) are therefore
  judged here on jam adjacency alone, which is not what they were designed
  for. A loss here is not a verdict on the layout.
- **Uniform ribbon and paper.** Ink depletion is a single scalar; real
  ribbons dry unevenly, and paper, platen, and strike force variation are
  ignored.
- **Parameter sensitivity.** Conclusions may depend on the disclosed
  parameters (Section 8). Treat small effective-WPM gaps as ties unless
  they persist across seeds, scenarios, and plausible parameters.
- **History unresolved.** Section 2 stands: this document does not know,
  and the simulation cannot tell us, why QWERTY is arranged as it is.

## 10. Command-Line Interface

`bin/typewriter` provides three subcommands:

```
bin/typewriter demo
bin/typewriter bench
bin/typewriter sim [--policy POLICY] [--scenario SCENARIO] [--seed SEED]
```

- `demo` prints a small comparison table (all layouts, one scenario).
- `bench` runs the full grid via `bench/bench.py` and writes
  `bench/results.json`.
- `sim` runs one simulation and prints its metrics as JSON.

Exit codes: `0` success; `2` refusal or usage error (including: simulation
core absent — nothing is fabricated in its place); `1` runtime error (core
present but failed). `bench/bench.py` follows the same convention and
refuses with exit code 2, writing no results file, when the core is absent.

## 11. References

None. In particular, no historical source is cited for Section 2, by
design: the accounts there are presented as contested, and a fabricated or
half-remembered citation would violate the honesty rules this document
exists to state. The binding project contract is `CONTRACT.md` in this
repository.
