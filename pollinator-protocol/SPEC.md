# Pollinator Protocol — Specification

```
Status:        Experimental. A simulation study, not a deployed protocol.
This document: RFC-style in layout only. It is NOT an IETF document, has
               no RFC number, and went through no standards process.
Simulation:    Everything specified here describes the model implemented
               in this repository (pollinator/sim.py). Numbers produced
               by bench/benchmark.py are simulation output, not
               measurements of any real system.
```

## Abstract

Isolated services ("flowers") need context from each other — an idea, a
config value, a learned fact — but have no direct channel. Mobile agents
("bees") wander between services carrying small context units ("grains")
the way pollinators carry pollen: a bee picks grains up at one flower and
deposits them at the next. The interesting question is the acceptance
policy: how much foreign context should a service let in, given that some
of what arrives is harmful and harmfulness cannot be observed directly?
This document specifies the grain format, the visit protocol, three
acceptance policies, a central-registry baseline for comparison, and the
abuse cases the model is honest about not solving.

## 1. Terminology

- **Flower** — an isolated service. Has a *species* (its group), a
  *knowledge set* (grains it has accepted), and an acceptance *policy*.
- **Bee** — a mobile agent with finite *carrying capacity*. Bees visit
  flowers in some order, picking up and depositing grains.
- **Grain** — one context unit. The thing that spreads.
- **Species** — a group label. Grains carry their origin species; a grain
  accepted by a flower of a different species is a *cross-pollination*.
- **Contamination** — a flower accepts a harmful grain. A contaminated
  flower may then spread that grain onward like any other.
- **Registry** — the centralised baseline: instead of bees, flowers
  submit grains to and poll a shared registry (Section 7).

The key words MUST, SHOULD, and MAY in this document describe the
simulation's behaviour so results are reproducible. They impose no
obligations on anyone building a real system; see Section 10 before
trying.

## 2. Grain format

A grain is an immutable record with five fields:

| Field     | Type          | Meaning                                             |
|-----------|---------------|-----------------------------------------------------|
| `id`      | string        | Unique identifier. Identity is by `id`: a flower that already knows a grain id treats re-delivery as *known*, not as a new acceptance. |
| `kind`    | `idea` \| `config` \| `contaminant` | What sort of context this claims to be. |
| `origin`  | string        | Species of the flower the grain came from.          |
| `fitness` | float, 0..1   | Observable quality signal. Higher looks better.     |
| `harmful` | boolean       | Ground truth. **Not observable by flowers** (Section 6). Exists so the simulation can score contamination. |

Validation: `kind` MUST be one of the three values; `fitness` MUST lie in
[0, 1]; `id` and `origin` MUST be non-empty strings. Invalid grains are
rejected at construction, never silently repaired.

Two special grains seed each run:

- The **target beneficial grain** starts in one flower's knowledge set.
  *Coverage* is the fraction of flowers that come to know it.
- The **contaminant** (when enabled) starts at a different flower. It is
  harmful, and it *mimics* a high fitness score (Section 6.2).

## 3. Flowers

A flower holds: `id`, `species`, `policy` (default `selective`), a
knowledge set of accepted grain ids (with the grains themselves), and a
`contaminated` flag that is set the first time it accepts a harmful
grain and never cleared within a run. There is no forgetting, no expiry,
and no remediation in this model — a deliberate simplification, listed in
Section 10.

Receiving a grain returns exactly one outcome:

- `known` — the grain id is already in the knowledge set. No state change.
- `accepted` — policy admitted it; it joins the knowledge set.
- `contaminated` — policy admitted it and it was harmful; it joins the
  knowledge set and the flower is now contaminated. (Contamination is an
  acceptance, not a separate path: the flower could not tell.)
- `rejected` — policy refused it. No state change.

## 4. Bees and the visit protocol

A bee has an `id`, a `capacity` (default 3 grains), and a `load` — the
grains currently on its body. One **visit** to a flower proceeds in two
phases, deposit first, then pickup:

1. **Deposit.** For each grain in the load, the flower applies its
   acceptance policy (Section 5). Accepted and contaminating grains are
   recorded (a deposit accepted by a flower whose species differs from
   the grain's origin counts as a cross-pollination); rejected grains
   stay on the bee or are dropped, per implementation, but are counted
   as rejections either way. A grain the flower already knows is neither
   an acceptance nor a rejection.
2. **Pickup.** The bee fills its remaining capacity with grains sampled
   from the flower's knowledge set. Pickup is indiscriminate: bees do
   not inspect fitness, kind, or origin, and cannot detect harmful
   grains. Whatever a flower knows — including a contaminant it
   accepted — is eligible to be carried onward.

A **tick** is one round in which every bee makes one visit (flower choice
is random, driven by the run's seeded RNG). A run is a fixed number of
ticks (default 200) over a fixed population (default 60 flowers, 4
species, 12 bees). Runs are deterministic per seed: same seed and
parameters, same result dict, byte for byte.

The visit protocol has no handshake, no authentication, and no notion of
a bee's identity or reputation. Any bee may visit any flower. That is the
point of the model — and its biggest gap versus reality (Section 9).

## 5. Acceptance policies

A policy is a pure function of the grain's *observable* fields (`kind`,
`origin`, `fitness`) and the flower's species. It MUST NOT consult
`harmful`; a policy that could would make the whole study trivial and
dishonest.

- **open** — accept everything. Maximum spread of everything, including
  the contaminant. The control group for "no gate at all".
- **selective** — always accept own-species grains. Accept a foreign
  grain only if its fitness is at least 0.7; reject foreign grains below
  that bar. This is a quality gate, not a safety gate: it filters weak
  foreign context, and a contaminant that mimics high fitness walks
  straight through it (Section 6.2).
- **strict** — accept own-species grains only. Foreign context never
  enters, so cross-pollination is zero by construction and coverage of a
  target grain is capped at its home species' share of the population.
  The control group for "no foreign input, ever".

Note what selective does *not* do: it does not inspect `kind` (a grain
claiming `kind=contaminant` is not a thing a real attacker would send,
and trusting a self-declared kind field would be theatre), and it does
not rate-limit, quarantine, or stage foreign grains for review. Those
would be reasonable real-world mechanisms; they are out of scope here so
the three policies stay cleanly comparable.

## 6. Contamination and mimicry (the honesty section)

### 6.1 Harmful is unobservable

The `harmful` flag is ground truth for scoring only. No flower, bee, or
policy can read it, and no observable field reliably correlates with it:
the contaminant is *designed* to look good. Any result of the form
"policy X kept contamination at zero" therefore means "policy X kept
foreign grains out" (strict) or "the contaminant never reached a flower
that would take it" — never "policy X detected the bad grain". Readers
MUST NOT cite this simulation as evidence that fitness gating detects
malicious context. It does not. That is, in a sense, the finding.

### 6.2 Mimicry

The contaminant mimics high fitness, at or above the selective threshold
of 0.7. This models the realistic case: harmful context (a poisoned
config, a plausible-but-wrong "fact", a prompt-injection payload dressed
as a helpful note) usually arrives looking *better* than average, not
worse, because whoever crafted it optimised for acceptance. A fitness
gate selects for exactly the grains an attacker would forge. Selective
policy should therefore be expected to slow low-quality noise while
doing little against a deliberate contaminant, and the benchmark
(Section 8) is set up to show that rather than hide it.

### 6.3 Spread after acceptance

Once contaminated, a flower's knowledge set includes the contaminant, so
visiting bees pick it up and carry it onward under the normal protocol.
Contamination is thus self-propagating through the same channel as
beneficial spread; there is no separate "infection" mechanism to tune.
The `contamination_rate` metric is the fraction of flowers contaminated
at end of run.

## 7. Central registry baseline

The alternative architecture: no bees. Flowers submit their grains to a
central registry and poll it each tick; the registry holds everything
submitted and distributes grains back with a per-tick bandwidth limit.
Acceptance policy still applies on receipt.

Expected trade-offs, which the benchmark measures rather than asserts:

- **Speed.** A registry is a broadcast medium: coverage should rise
  faster than bee-mediated spread, bandwidth permitting.
- **Blast radius.** A poisoned registry — or simply a registry that
  faithfully distributes a contaminant someone submitted — spreads the
  contaminant to every polling flower at broadcast speed. The same
  channel that makes it fast makes it dangerous, and there is one place
  to poison instead of sixty flowers to visit.
- **Trust concentration.** Bees require trusting no one in particular
  and everyone a little; a registry requires trusting one operator
  completely. The simulation models the mechanics, not the governance.

The registry configuration in the benchmark runs with the `selective`
policy so the comparison isolates the transport (bees vs registry), not
the gate.

## 8. Metrics and benchmark

Each run reports: `coverage` (fraction of flowers knowing the target
grain at end of run), `time_to_90` (first tick at which coverage reached
90%, or null if it never did), `contamination_rate`,
`cross_pollinations`, `rejections`, `accepted`, and `mean_knowledge`
(average knowledge-set size).

`bench/benchmark.py` runs the full matrix — policies open / selective /
strict plus the registry baseline, contaminant on and off, at least five
seeds per cell — and writes `bench/results.json` with per-seed raw runs
and per-cell means. Rules for honest reporting:

- Results are generated by running the benchmark against the real core.
  If the core is absent, the benchmark refuses (exit 2) and writes
  nothing. Fabricated or hand-edited numbers are a defect.
- `time_to_90` is averaged only over runs that reached 90%, and the
  fraction of runs that reached it is reported alongside, so a fast mean
  over two lucky seeds cannot masquerade as typical.
- Losses are reported as-is. If selective contaminates as badly as open,
  or the registry beats bees on every axis, that is the result.

## 9. Abuse considerations

- **Poisoned bees.** A bee is unauthenticated and its load is
  uninspected. A malicious or compromised bee can carry a contaminant
  directly to chosen flowers, skipping the random walk. The model has
  no defence; strict policy is the only gate that stops a foreign
  contaminant regardless of carrier, at the cost of all foreign input.
- **Poisoned registry.** One submission reaches every poller (Section 7).
  Registry compromise is total compromise of the distribution channel.
  Mitigations a real system would need — submission signing, provenance,
  staged rollout, revocation — are absent here by design and listed as
  limits, not solved problems.
- **Mimicry / fitness forgery.** Fitness is self-asserted. Nothing in
  the grain format binds fitness to evidence. Selective policy therefore
  gates on an attacker-controlled signal (Section 6.2).
- **Origin spoofing.** `origin` is also self-asserted. A grain claiming
  the receiver's own species bypasses selective and strict alike. The
  simulation does not model spoofing; a real deployment without origin
  authentication would find strict policy's guarantee void. This is the
  single largest gap between the model and reality.
- **Sybil flowers / species squatting.** Species membership is assumed
  honest and fixed. Nothing prevents a hostile flower from declaring
  itself a member of every species.
- **Capacity exhaustion.** Bee capacity is finite but flowers accept
  unbounded knowledge. A flood of junk grains inflates knowledge sets
  and pickup sampling dilutes the target grain. Not modelled beyond
  capacity itself.

## 10. Honest limits

- This is a **simulation**. Flowers are not services, bees are not
  agents, grains are not context windows. It can illustrate trade-offs
  (spread speed vs blast radius, gating vs openness); it cannot validate
  a real architecture.
- No authentication, provenance, signing, revocation, expiry, forgetting,
  or remediation. Real context-sharing needs most of those.
- Fitness is a single scalar. Real context quality is not.
- Bee movement is uniform-random; real agents have tasks, routes, and
  preferences that would change spread patterns completely.
- Populations are small and static (tens of flowers, fixed species).
  Nothing here scales-claims to thousands of services.
- Determinism per seed makes runs reproducible; it does not make them
  representative. The benchmark averages over seeds for exactly this
  reason, and even then the parameter choices (0.7 threshold, capacity 3,
  200 ticks) are modelling choices, not findings.

## 11. CLI

`bin/pollinator` exposes two subcommands:

- `demo` — run one simulation (defaults: selective policy, contaminant
  on) and print a human-readable summary.
- `bench` — run the Section 8 benchmark and write `bench/results.json`.

Exit codes: `0` success; `2` the simulation core (`pollinator/sim.py`)
is absent, so nothing was run and nothing was written; `1` usage error
or a run that failed. The distinction matters: exit 2 means "not built
yet", never "results are zero".
