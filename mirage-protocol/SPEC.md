# Mirage Protocol — Specification

> ## ⚠ RESEARCH TOY — NOT A SECURITY PRODUCT
>
> **Nothing in this document protects anyone.** Mirage Protocol is a
> simulation for studying why plausible-deniability ideas largely fail in
> practice. It is not cryptography, not a product, not advice, and must not
> be relied on for safety, privacy, or legal protection. It contains **no
> instructions to evade law**, defeat lawful process, or deceive anyone in
> a real encounter. Where deniability would conflict with a legal duty,
> the legal duty wins; get independent legal advice for real situations.

```
Title:        Mirage Protocol (simulation model)
Status:       Informational — research toy
Style:        RFC-style layout for readability only
NOT IETF:     This is NOT an IETF document, NOT an RFC, NOT a standard,
              NOT reviewed by any standards body, and carries no
              authority of any kind.
Version:      0.1 (crazy slate 9, Slice B)
Contract:     CONTRACT.md is binding where this file and it disagree.
```

## Abstract

Mirage Protocol models a deniable-encryption *concept*: a container that
presents an innocent decoy volume under a duress key and a real volume
under a true key, optionally with traffic mirages (cover traffic). The
model exists to measure the costs of that concept — overhead, decoy
maintenance, believability decay, metadata leakage, and detection
probability — against a plain end-to-end-encryption baseline, on identical
seeded demand. The expected result, stated up front, is that the deniable
policies mostly **lose**: they cost more, demand constant upkeep, and still
leak through metadata and behaviour. Losses are published, not hidden.

## 1. Terminology

The key words MUST, MUST NOT, SHOULD, and MAY in this document describe
the *simulation's* internal consistency only. They impose no requirement
on any real system and confer no security property.

- **Container** — the modelled storage/transport unit holding volumes.
- **Real volume** — the volume the simulated user actually cares about.
- **Decoy volume** — an innocent-looking volume presented under a duress
  key. In the model it is content that must stay plausible over time.
- **Duress key / true key** — modelled credentials selecting which volume
  is presented. Labels in a simulation, not a safety mechanism.
- **Traffic mirage** — modelled cover traffic intended to make real
  traffic patterns less distinctive, at a bandwidth/latency cost.
- **Believability** — a modelled score (0..1) for how plausible the decoy
  looks to a simulated observer, given its freshness and consistency.
- **Policy** — a strategy under test (Section 4).
- **Scenario** — an observer/pressure condition under test (Section 5).

## 2. Non-goals and hard limits

1. This specification MUST NOT be read as a design for a deployable
   deniable-encryption system. The container's layering is a toy
   XOR-stream stand-in, **explicitly not cryptography**; it provides no
   confidentiality, integrity, or deniability against anyone.
2. No parameter in the model is calibrated against a real adversary,
   real forensic tooling, or real human behaviour. Numbers are for
   comparing policies *inside the model*, never for predicting outcomes
   in the world.
3. The model does not cover compelled-disclosure law, border/search
   powers, employer/school device rules, or court orders, all of which
   vary by jurisdiction and can make "deniability" legally irrelevant or
   itself unlawful to attempt. See `THREAT_MODEL.md` §6 and
   `WHY_NOT_YET.md`.
4. Social limits are real limits: a decoy that fools a script may insult
   or endanger a person, escalate a confrontation, or destroy trust.
   The simulation scores none of that; absence from the model is not
   absence from life.

## 3. Model overview

### 3.1 Deniable container concept (modelled, not built)

A container holds a real volume and a decoy volume. Presenting the duress
key yields the decoy; presenting the true key yields the real volume.
The simulation tracks sizes, freshness, and consistency of both volumes;
it does not implement real key derivation, real encryption, or any
mechanism that would make the two volumes cryptographically
indistinguishable. That indistinguishability is the hard research problem
(see `WHY_NOT_YET.md`); assuming it in a toy and then claiming it in
reality would be fabrication.

### 3.2 Decoy volumes and believability decay

A decoy is not a static file. In the model, believability **decays** over
time unless the decoy is actively maintained (fresh innocent content,
timestamps and usage patterns consistent with claimed use). Maintenance
actions are counted (`maintenance_cost`) precisely so the burden is
visible: a decoy nobody tends becomes a stale, suspicious artefact, and
`detection_probability` rises accordingly. Behavioural mismatch — the
decoy's story disagreeing with observable behaviour — decays
believability faster than mere age.

### 3.3 Traffic mirages

The `deniable_mirage` policy adds cover traffic. In the model this can
reduce `metadata_leak` somewhat while increasing `overhead_ratio`
substantially. Cover traffic does not erase metadata: endpoints, timing
correlations, total volume, and the mere presence of a mirage-capable
client remain observable. The benchmark exists to price that trade-off,
not to declare it won.

### 3.4 Determinism and identical demand

Runs are deterministic per seed (default `seed=42`). Policies are
compared on **identical seeded demand** so differences come from the
policy, not from luck. Any comparison that changes the seed, ticks, or
demand between policies is invalid and MUST NOT be published as a result.

## 4. Policies

| Policy | Meaning |
|---|---|
| `plain` | Plain end-to-end-encryption baseline. No decoy, no mirage. The honest comparator. |
| `deniable` | Decoy volume + duress key, no cover traffic. |
| `deniable_mirage` | Decoy volume + duress key + traffic mirages. |

## 5. Scenarios

| Scenario | Modelled pressure |
|---|---|
| `casual` | Ordinary use, no adversary pressure. Baseline costs. |
| `coercion` | Duress-key disclosure is demanded in the simulation. Models presentation of the decoy; models nothing about real-world safety or law. |
| `forensic` | Device is imaged and the decoy is analysed offline. Staleness and mismatch drive detection. |
| `long_term` | Months of use. The decoy must stay believable the whole time; decay and upkeep dominate. |
| `metadata_rich` | A network observer sees rich metadata. Content deniability is largely beside the point. |

## 6. Core API (Slice A, `mirage/`)

```python
run_simulation(policy, scenario, seed=42, ticks=...) -> dict
run_trace(...)  # per-tick trace for the demo
```

Stdlib only, deterministic per seed, JSON-serialisable metrics:

| Metric | Meaning |
|---|---|
| `overhead_ratio` | Bytes vs the `plain` baseline (1.0 = same). |
| `decoy_believability` | Final (and minimum over the run where reported), 0..1. |
| `detection_probability` | Modelled probability the decoy is detected as a decoy, 0..1. |
| `metadata_leak` | Modelled metadata exposure, 0..1. |
| `maintenance_cost` | Decoy upkeep actions demanded of the simulated user. |
| `usability_cost` | Modelled friction imposed on ordinary use. |
| `real_delivered` | Whether/how much real content was delivered. |
| `decoy_presented` | Whether/how often the decoy was presented. |

Slice B (this slice) consumes that API; it does not redefine it. If the
core is absent, the benchmark and CLI **refuse** (exit 2) rather than
fabricate numbers.

## 7. Benchmark and CLI contract

- `bench/bench.py` runs every policy × scenario on one seed and writes
  `bench/results.json`. Without an importable `mirage` core exposing
  `run_simulation`, it exits **2**, writes no results, and says why.
- `bin/mirage demo|bench|sim` exits **0** on success, **2** when the core
  is missing (refusal, not failure of the user), and **1** on usage or
  runtime error. `bin/mirage` is executable (mode 100755 in git).
- Results files record seed, ticks, policies, and scenarios alongside
  metrics, so a reader can reproduce or refute them.

## 8. Security considerations

There are none, in the sense that this toy provides no security. The
honest security statement is the banner at the top of this file plus
`THREAT_MODEL.md`: coercion, forensics, metadata, and behaviour each
defeat naive deniability in ways the model only gestures at, and law and
social context can defeat it before technology is even consulted. Anyone
needing real protection needs established tools, expert advice, and a
lawyer — not this repository.

## 9. Ethics

Studying why deniability fails is legitimate research; shipping a
half-working deniability tool that people might trust with their safety
would not be. That is why the banner is prominent, the losses are
published, the toy layering is labelled not-cryptography, and this
specification contains no operational guidance for deceiving an
adversary, an official, an employer, or anyone else.
