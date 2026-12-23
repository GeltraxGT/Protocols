# Abacus Protocol Specification

```
Document:        ABACUS-001
Category:        Experimental / research toy
Status:          Draft, implemented as a simulation in this repository
Intended use:    Modelling bead arithmetic as visible state
```

> **This is not an IETF document.** It is not an RFC, was not produced by
> the IETF, has no IETF stream, consensus, or review behind it, and must
> not be cited as one. It borrows only the *style* of an RFC — numbered
> sections, normative keywords, and explicit failure modes — because that
> style forces precision about encoding, operations, and measurement.

## Abstract

The Abacus Protocol models decimal arithmetic on rods of beads, where the
register is *visible*: the value of the machine is exactly what an observer
can see and re-read. Two rod styles are defined — soroban (canonical,
one representation per digit) and suanpan (redundant, several
representations per digit) — and contrasted in simulation with an invisible
binary register machine. The point of the exercise is measurement, not
nostalgia: visible state costs bead moves and ticks, and in return it makes
some errors detectable by position alone. This specification defines the
rod encoding, the operations, carry rules, error detection, the benchmark
measurement rules, and the abuse and failure modes (bead slip, misread,
carry omission) that any conforming implementation or benchmark in this
repository must honour.

## 1. Terminology

The key words **MUST**, **MUST NOT**, **SHOULD**, and **MAY** in this
document are to be interpreted as in RFC 2119 / RFC 8174, as a matter of
local convention only (see the disclaimer above).

- **Rod**: one decimal digit position. Rods are ordered; the rightmost rod
  is the least significant digit (units), its neighbour the tens, and so on.
- **Heaven bead**: a bead above the reckoning bar, worth 5 when engaged
  (moved toward the bar).
- **Earth bead**: a bead below the bar, worth 1 when engaged.
- **Engaged**: moved toward the reckoning bar so that it counts.
- **Canonical state**: the unique bead arrangement a conforming operation
  leaves behind for a given digit (Section 3).
- **Slip**: an unintended bead movement — a bead engages or disengages
  without an operation requesting it.
- **Trace**: the record an operation returns: bead moves, carries, and the
  intermediate rod states or descriptions.
- **Policy**: a simulated machine/operator strategy (Section 8).
- **Scenario**: a seeded workload a policy is run against (Section 8).

## 2. Rod encoding

Each rod encodes one decimal digit as `5 * heaven + earth`, where `heaven`
is the number of engaged heaven beads and `earth` the number of engaged
earth beads.

### 2.1 Soroban rod

| Property        | Value                                   |
|-----------------|-----------------------------------------|
| Heaven beads    | 1                                       |
| Earth beads     | 4                                       |
| Digit range     | 0–9                                     |
| Representations | Exactly one per digit (canonical only)  |

`heaven ∈ {0, 1}`, `earth ∈ {0, 1, 2, 3, 4}`, digit `= 5*heaven + earth`.
Every digit 0–9 has exactly one encoding: 0–4 are earth only, 5 is the
heaven bead alone, 6–9 are heaven plus 1–4 earth beads. There is no bead
left over to represent anything else, so any state outside these bounds —
for example `earth = 5`, or `heaven + earth` implying a digit above 9
without a carry — is an impossible state and MUST be reported by `check()`
(Section 6) rather than silently normalised.

### 2.2 Suanpan rod

| Property        | Value                                   |
|-----------------|-----------------------------------------|
| Heaven beads    | 2                                       |
| Earth beads     | 5                                       |
| Digit range     | 0–9 canonical, up to 15 raw             |
| Representations | Redundant: several per digit            |

`heaven ∈ {0, 1, 2}`, `earth ∈ {0..5}`, raw value `= 5*heaven + earth`
ranges 0–15. Digits therefore have redundant representations (5 can be one
heaven bead or five earth beads; 10 can be two heaven beads, and so on).
Redundancy is the whole point of the style: it permits intermediate states
during a calculation and, crucially, makes some slips *visible* as
non-canonical states (Section 6), at the cost of extra beads to move and
to audit.

### 2.3 Machine state

An abacus is a fixed number of rods of one style:
`Abacus(rods, style="soroban" | "suanpan")`. Its value is the decimal
number formed by the rod digits, most significant rod first.
`set_value(int)` MUST leave every rod canonical; `value()` MUST read the
rods as they are. Values that do not fit in the available rods, and
negative results, are errors: an implementation MUST NOT wrap, truncate,
or saturate silently.

## 3. Canonical form

A rod is canonical when it is in the unique soroban encoding of its digit
(Section 2.1) — for a suanpan, when it uses at most one heaven bead and at
most four earth beads, i.e. the soroban subset of its beads. After any
completed operation (`set_value`, `add`, `subtract`, `multiply`) every rod
MUST be canonical. Non-canonical states MAY exist transiently inside an
operation and MAY be injected deliberately (slip injection, Section 6.2),
but a completed operation that leaves a non-canonical rod is a bug, and
`check()` MUST be able to say so.

## 4. Operations

All operations return a trace: a dict with at least `moves` (bead moves),
`carries` (carry/borrow propagations), and `steps` (rod states or
descriptions, in order). Traces are part of the protocol: an operation
that cannot account for its moves cannot be audited, which defeats the
purpose of visible state.

### 4.1 Addition

`add(n)` adds a non-negative integer digit by digit. On each rod, engage
earth beads up to four; engaging the fifth unit of a digit is done by
engaging the heaven bead and clearing the earth beads (the 5-complement:
adding `k` where direct engagement is impossible is `+5 - (5-k)`). When a
rod would exceed 9, it wraps to `digit - 10` and carries 1 to the next rod
(the 10-complement), and that carry may itself cascade. A carry out of
the most significant rod is an overflow error (Section 2.3), never a
silent wrap.

Example: `7 + 5` on one rod — heaven plus two earth, add five: clear the
rod to 2 and carry 1, giving `12` across two rods.

### 4.2 Subtraction

`subtract(n)` is addition's mirror: disengage beads directly where
possible, use the 5-complement where not, and borrow 1 from the next rod
(adding 10 to the current rod) when the rod cannot cover the digit. A
borrow out of the most significant rod — a negative result — is an error.

### 4.3 Multiplication

`multiply(n)` is defined as repeated / partial-product addition: for each
digit of the multiplier, add the appropriately shifted partial product,
accumulating moves and carries across all of them into one trace. This is
deliberately the naive, auditable method. An implementation MUST NOT
compute the product with host integer arithmetic and then set the rods to
the answer while reporting a trace it did not perform; the trace counts
are measurements, and fabricated measurements are the one unforgivable
sin in this repository (Section 8.3).

### 4.4 What operations must not do

- MUST NOT change rods the operation does not touch.
- MUST NOT leave a rod non-canonical on completion (Section 3).
- MUST NOT hide a carry: every carry/borrow propagation is counted in the
  trace, including cascades.

## 5. Carry rules

1. A rod digit exceeding 9 MUST carry exactly 1 to the next more
   significant rod and retain `digit - 10`.
2. Carries propagate left until a rod can absorb the extra unit without
   exceeding 9; each rod the carry passes through counts in the trace.
3. The 5-complement and 10-complement techniques (Sections 4.1–4.2) are
   how carries and borrows are *performed* with beads; they do not change
   the arithmetic, only the move count, which is precisely what is being
   measured.
4. Carry omission — completing an addition whose rod exceeded 9 without
   propagating — is a named failure mode (Section 9.3), not a rounding
   choice. In a canonical machine it leaves an impossible or
   non-canonical rod, which is what makes it detectable.

## 6. Error detection by position

`check() -> list[str]` inspects bead positions only — never the expected
answer — and returns one human-readable issue per problem found, or an
empty list for a clean canonical machine. It MUST detect at least:

- impossible states for the style (e.g. `earth = 5` or `heaven = 2` on a
  soroban rod, however they were injected);
- non-canonical suanpan representations (more than one heaven bead or
  more than four earth beads engaged on a rod at rest);
- a rod whose raw value exceeds 9 without a carry having been taken.

Detection by position has a hard limit, and implementations and write-ups
MUST state it: a slip that lands on *another canonical digit* (an earth
bead engaging on a rod showing 2, making a perfectly legal 3) is
undetectable by position. Position checking catches impossible and
non-canonical states; it does not catch plausible wrong answers. That gap
is measured, not argued away (Section 8).

### 6.1 Audit

Because the state is visible, a second reader can re-read the rods and
compare against an expected value or a trace. Audit is a scenario, not a
property: it costs ticks, and the benchmark charges for it.

### 6.2 Slip injection

For simulation, an implementation MUST support injecting a slip: moving
one bead unintentionally, outside any operation. Slips are how the noisy
operator scenario creates errors whose detection (or not) is then
measured. A slip MUST NOT be recorded in any operation trace — that is
what makes it an error rather than a step.

## 7. Policies

The simulation compares three policies on identical workloads:

- **`soroban`** — visible, canonical. Errors are detectable only when a
  slip produces an impossible state.
- **`suanpan`** — visible and redundant, with position checking
  (`check()` run as part of the policy). Expected to catch slips the
  soroban misses, at a cost in moves and ticks.
- **`register`** — an invisible binary register machine model: fast,
  compact, and with no visible state to audit; a corrupted register is
  just a different number.

## 8. Measurement rules

### 8.1 Interface

```python
simulate(policy, scenario, seed=42) -> dict          # one run's metrics
run_benchmark(seeds=(42, 43, 44, 45, 46)) -> dict    # aggregated means
```

`run_benchmark` returns a dict with keys `policies`, `scenarios`, and
`results`, where `results` is a nested dict
`policy -> scenario -> metric means`.

### 8.2 Scenarios and metrics

Scenarios: `addition_chain`, `multiplication`, `noisy_operator`, `audit`,
`large_numbers`. Every policy MUST face the identical seeded workload for
a given scenario and seed — same operands, same slip positions, same
audit points. A comparison in which policies see different work is void.

Metrics per run: `completed`, `correct`, `undetected_errors`,
`detected_errors`, `mean_ops` (bead moves, or register operations for the
register policy), `mean_ticks`, and `error_rate`. Means in
`run_benchmark` are taken over the given seeds, and the seeds used MUST be
reported alongside any published numbers.

### 8.3 Honesty rules

- Benchmarks MUST be produced by running the core simulation. Tooling
  (`bench/bench.py`, `bin/abacus bench`) MUST refuse with exit code 2
  rather than fabricate, estimate, or reuse stale numbers when the core
  is absent.
- Expected direction, stated in advance so it can be wrong in public: the
  register policy wins throughput (`mean_ops`, `mean_ticks`); visible
  beads win audit and error detection; the suanpan position check catches
  slips the soroban misses, at a moves cost. If the numbers say
  otherwise, the numbers are published as they are, losses included.
- Simulated ticks and ops are model units, not wall-clock time and not
  human performance. They MUST NOT be presented as either.

## 9. Abuse and failure modes

### 9.1 Bead slip

A bead moves unintentionally (Section 6.2): vibration, a brushed sleeve,
a hurried hand. If the resulting state is impossible or non-canonical,
`check()` detects it. If it is another canonical digit, nothing in the
machine knows. Mitigations are procedural — position checks, audit,
re-reading — and each costs the ticks the benchmark charges.

### 9.2 Misread

The rods are correct and the reader is wrong: heaven bead overlooked,
rod misaligned, digit transposed when copying the result out. Visible
state makes misreads *correctable* (the state is still there to re-read,
unlike a register that has moved on) but does not prevent them. A
simulation that models operator noise MUST distinguish a misread of a
correct state from a corrupted state, because only the second is an
arithmetic error.

### 9.3 Carry omission

An addition or subtraction completes without propagating a carry or
borrow (Section 5, rule 4). On a canonical machine this leaves an
impossible/non-canonical rod and is detectable by position; if the
operator "tidies" the rod by hand without carrying, the result is a
plausible wrong answer and is not. Implementations MUST NOT tidy on the
operator's behalf.

### 9.4 Overflow and underflow

Results beyond the rod count, and negative results, MUST fail loudly
(Section 2.3). A machine with more rods is the fix; wraparound is not.

### 9.5 Adversarial use

This protocol provides no confidentiality, integrity, or authenticity.
Beads can be moved by anyone who can reach them, and a photograph of a
correct abacus proves nothing about when it was correct. Do not use bead
position as a security control. The only adversary modelled here is
entropy: slips, misreads, and omitted carries.

## 10. Honest limits

- This is a research toy and simulation. It models bead arithmetic; it is
  not a calculator product, not a protocol for exchanging numbers between
  systems, and not evidence about how fast or accurately trained human
  operators are.
- The register policy is a deliberately simple model, not a CPU. Its
  throughput win is a statement about the model, and its audit loss is
  structural (nothing to look at), not a claim about real machines, which
  have logs, checksums, and ECC that this model omits on purpose.
- Position checking detects impossible and non-canonical states only
  (Section 6). Canonical-but-wrong digits pass. Any summary that omits
  this is overselling.
- Move and tick counts depend on the complement techniques chosen
  (Section 5, rule 3). A different technique set is a different
  measurement and MUST be reported as one.
- Redundancy is not free: suanpan rods carry more beads to move, check,
  and misread. Whether the detection win is worth it is what the
  benchmark is for.

## 11. Conformance

An implementation conforms to this specification if it provides the rod
model and operations of Sections 2–5, `check()` and slip injection as in
Section 6, the simulation interface and measurement rules of Sections
7–8, and tooling that refuses (exit 2) rather than fabricates when the
core is absent. The command-line surface is:

```
bin/abacus demo|bench|sim    # exit 0 success, 2 core absent (refusal),
                             # 1 usage or runtime error
```

## 12. References (informal)

- Soroban and suanpan practice: standard descriptions of the Japanese
  1:4 and Chinese 2:5 abacus, their complement techniques, and canonical
  digit forms. Cited as background for the encoding, not as authority
  over this simulation.
- RFC 2119 / RFC 8174: source of the normative keywords, borrowed as
  style only (see the disclaimer at the top).
