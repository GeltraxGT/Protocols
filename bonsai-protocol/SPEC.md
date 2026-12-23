# Bonsai Protocol — Specification

```
Title:    Bonsai Protocol: pruning as architecture for software services
Status:   Experimental (simulation study)
Version:  0.1
```

> **This is not an IETF document.** It has no RFC number, was not reviewed
> by the IETF, the IESG, or any standards body, and creates no standard.
> It merely borrows the RFC writing style (numbered sections, normative
> keywords, abuse considerations) because that style forces precision.
> The keywords MUST, MUST NOT, SHOULD, SHOULD NOT and MAY below are a
> local convention in that borrowed style; they bind only implementations
> that claim to follow this specification, and nobody else.

> **Simulation label.** Everything specified here is exercised by a
> simulation (`bonsai/` core, `bench/bench.py`, `bin/bonsai`, the web
> demo). Numbers produced by those tools measure the mechanism inside
> the model. They do not measure real trees, real services, or real
> teams, and MUST NOT be quoted as if they did.

## Abstract

A service under feature pressure grows the way an untended tree grows:
every branch that was ever wanted stays, maintenance cost rises faster
than size, health decays, and eventually someone proposes a rewrite —
the equivalent of cutting the tree down and planting a new one. The
Bonsai Protocol is the opposite discipline: keep the service small on
purpose. A target pot size bounds growth; pruning removes the lowest
value-density branches when the pot is exceeded; wiring pays a shaping
cost to bend growth toward an intended form; repotting migrates the
service to a new pot (platform) when roots bind; root pruning cuts
accumulated dependencies; and seasons alternate growth with rest, when
pruning is cheaper and health recovers.

Two baselines define what the protocol must beat to be interesting:
`unpruned` (accept everything, never prune) and `rewrite` (grow
unpruned, then periodically rewrite big-bang). The protocol is expected
to lose sometimes — overhead in calm conditions, rejected and pruned
value under flood, downtime at repotting — and those losses are part of
the result, not an embarrassment to tune away.

## 1. Terminology

- **Branch** — a feature (or feature area) with a size (code, surface,
  operational weight) and a delivered value. Branches age; under
  obsolescence their value density decays, so yesterday's feature
  becomes today's dead wood.
- **Value density** — delivered value per unit size. The pruning
  criterion. A branch can be valuable and still be pruned if it is
  huge; a branch can be small and still be pruned if it is worthless.
- **Pot** — the platform and budget the service lives in, with a target
  size. The pot is a deliberate constraint, not an accident of hosting.
- **Root mass / root-bound** — accumulated dependency and platform
  coupling, expressed as a 0..1 `root_bound` measure. At 1 the roots
  have nowhere to go: growth chokes and health suffers.
- **Wiring** — shaping work: refactoring, API design, guardrails,
  conventions. Costs effort now, improves shape, reduces incident rate.
  Wire left on too long scars; wiring is not free and not permanent.
- **Repotting** — migration to a new pot (platform, runtime, major
  framework) when roots bind. Costs migration effort, causes a brief
  value dip, resets `root_bound`, and slightly enlarges the pot.
- **Root pruning** — cutting dependency mass directly: removing
  libraries, vendoring less, deleting dead integrations. Small health
  dip, then gain.
- **Season** — a phase of the calendar. *Growth* seasons admit feature
  pressure at full rate. *Rest* seasons slow growth, recover health,
  and make pruning cheaper.
- **Health** — a 0..1 summary of how well the service is coping:
  incident pressure, decay, and care relative to size.
- **Incident** — a failure event whose rate scales with size and with
  poor health/shape.
- **Tick** — one discrete time step of the simulation. A tick is not a
  day, a sprint, or any real unit.

## 2. The pruning protocol

### 2.1 Admission

Feature requests arrive as a seeded trace (Section 7). Under the
`bonsai` policy a request MAY be admitted, deferred, or rejected.
Rejection is a first-class outcome and its value MUST be accounted as
`rejected_value`; a policy that looks good only by hiding what it
turned away is cheating (see Section 8).

### 2.2 Trigger

Pruning is triggered when total size exceeds the target pot size.
Pruning MUST NOT be purely calendar-driven ("delete something every
Friday") nor purely crisis-driven ("only when health collapses"); the
pot bound is the trigger, seasons modulate the price (Section 6).

### 2.3 Selection

When over the pot, branches are pruned lowest value-density first
until size is back within the pot or no prunable branch remains.
Selection MUST use current (decayed) value density, not the value the
branch had when it was planted. Pruned value MUST be accounted as
`pruned_value` and pruned count as `pruned_count`; pruning is a cost
paid in value and effort (`pruning_cost`), never a free win.

### 2.4 What pruning is not

Pruning is not a rewrite. It removes branches incrementally while the
trunk — identity, data, users, history — survives. The `rewrite`
baseline exists precisely to price the alternative: grow until a
size/health threshold, then cut hard, lose some delivered value, reset
health high, and pay a large one-off cost. If a "pruning" event removes
most of the tree, it is a rewrite and MUST be accounted as one.

### 2.5 Trunk protection

Some branches are load-bearing regardless of value density (auth, data
integrity, legal obligations). An implementation MAY mark branches
unprunable, but MUST declare the marking rule in advance and MUST
report how much size is exempt; an undeclared exemption is pot-size
gaming (Section 8.4).

## 3. Wiring

Wiring is paid shaping: effort spent bending growth toward an intended
form before it hardens. In the model, wiring costs per tick, improves
shape, and reduces the incident rate for a given size and health.

- Wiring MUST be accounted as a cost; "architecture" that appears free
  in the ledger is a modelling error.
- Wiring SHOULD be applied during growth, when branches are still
  pliable; wiring a mature, lignified branch is a refactor with a
  breakage risk, priced accordingly.
- Wiring has diminishing returns and a scarring risk if over-applied:
  a service wired everywhere is a service that cannot grow anywhere.
  Implementations SHOULD cap wiring benefit.
- Wiring is not pruning. Wiring changes the shape of what stays;
  pruning decides what stays.

## 4. Repotting (migration)

When `root_bound` crosses a declared threshold, the service is
repotted: migrated to a new pot.

- Repotting MUST charge a migration cost and SHOULD model a brief
  value dip (downtime, re-learning, dual-running).
- Repotting resets `root_bound` toward zero and MAY enlarge the pot
  slightly. It MUST NOT enlarge the pot without bound; a pot that
  grows whenever it binds is no pot at all (Section 8.4).
- Repotting MUST NOT reset branch value, size, or history. The tree
  moves; it does not become a different tree. (That is a rewrite.)
- Repotting too often is its own pathology: migration as a hobby.
  The threshold and the cost exist to make frequency hurt.
- `repot_count` MUST be reported. A policy that wins by silently
  repotting every season has not won.

## 5. Root pruning

Root pruning cuts dependency mass directly, without moving pots:
removing a library, an integration, a data store, a build step.

- It SHOULD model a small immediate health dip (the cut hurts) followed
  by a gain (less mass to feed, lower `root_bound` growth).
- Root pruning is cheaper than repotting and less effective; it delays
  root binding, it does not abolish it.
- Cutting roots that feed live branches is damage, not pruning.
  Implementations SHOULD tie root cuts to pruned or dead branches
  where the model allows.

## 6. Seasons

Time alternates between growth and rest seasons.

- **Growth:** feature pressure arrives at full rate; admission and
  wiring dominate; pruning is at full price.
- **Rest:** growth slows, health recovers, pruning is cheaper. Rest is
  when deferred cuts SHOULD be made and when root pruning SHOULD be
  scheduled.
- Seasons MUST be declared in the scenario, identical across policies
  for a given scenario+seed, and visible in per-tick history
  (`season` is `"growth"` or `"rest"`).
- A policy MUST NOT declare a permanent rest season to dodge feature
  pressure; rejected value during rest is still rejected value.
- Seasons are a modelling device for cadence (freeze windows,
  hardening sprints, quiet quarters), not a claim that real teams
  hibernate.

## 7. Measurement rules

These rules exist so the comparison means something. An implementation
claiming Bonsai Protocol numbers MUST follow them.

1. **Identical trace.** For a given scenario+seed, every policy faces
   the identical seeded feature-request trace, generated up front and
   deep-copied per policy. A policy MUST NOT get an easier winter.
2. **Determinism.** Same policy, scenario and seed ⇒ same result.
   Unknown policy or scenario names MUST raise an error, never fall
   back to a default.
3. **Full ledger.** Report, per run: `final_size`, `peak_size`,
   `mean_size`, `final_health`, `min_health`, `delivered_value`,
   `rejected_value`, `pruned_value`, `pruned_count`,
   `maintenance_cost`, `pruning_cost`, `repot_count`, `rewrite_count`,
   `incidents`, `total_cost`, `cost_per_value`, `value_per_size`,
   `final_branches`, and per-tick `history` (`tick`, `season`, `size`,
   `branches`, `health`, `value`, `cost`, `pruned`, `root_bound`).
   Health and `root_bound` are in 0..1; sizes are ≥ 0.
4. **Benchmark grid.** `bench/bench.py` runs all policies × all
   scenarios × at least five fixed seeds and writes
   `bench/results.json` with per-scenario/policy means of the headline
   metrics. Means MUST state their seed set and run count.
5. **No fabrication.** If the simulation core is absent, the benchmark
   and CLI MUST refuse (exit 2, clear message) and write nothing. A
   results file MUST only ever be produced by actually running the
   core. Hand-written, stale, or "illustrative" numbers in
   `results.json` are a protocol violation.
6. **Honest losses.** Constants are chosen and documented in code, not
   tuned until bonsai wins. Scenarios where bonsai loses (calm
   conditions where pruning overhead buys nothing; floods where
   rejected value dominates; droughts where nobody can afford wiring)
   MUST be reported with the wins.
7. **Simulation label.** Every surface that shows numbers — CLI,
   benchmark output, demo, README — MUST label them as simulation.
8. **Baselines always present.** `unpruned` and `rewrite` results MUST
   be reported alongside `bonsai`. A bonsai number without its
   baselines is marketing.

### 7.1 Scenarios

At minimum: `steady_pressure` (ordinary demand), `feature_flood`
(arrival rate far beyond the pot), `shifting_taste` (high obsolescence;
value density decays fast), `maintenance_drought` (care budget cut),
and `legacy_debt` (large initial size, heavy roots). Each scenario
declares ticks, arrival rate, value/size distributions, obsolescence
rate, maintenance budget, and initial size/branches.

## 8. Abuse considerations

Any metric that decides what gets deleted will be gamed. The protocol
names the games so implementations can defend against them — in the
model where possible, in governance where not.

### 8.1 Feature stuffing

Splitting one feature into many small branches, or bundling a weak
feature onto a strong branch, to manipulate value density: the stuffed
branch looks dense, or the weak feature hides inside a branch too
valuable to prune. Defences: measure density at a declared granularity;
count size honestly including shared trunk cost; audit branches whose
size grows without value growth. In the simulation, branch size and
value are drawn from declared distributions precisely so stuffing has
nowhere to hide — a reminder that the real defence is measurement
integrity, not the pruning rule.

### 8.2 Value lying to survive pruning

Inflating a branch's claimed value (vanity metrics, double-counted
users, "strategic" multipliers) so its density never falls to the
cut line. Defences: value MUST come from observed delivery, not
self-report by the branch's owner; decay MUST apply to claimed value
exactly as to real value; a branch whose value is never re-measured
SHOULD decay faster, not slower. The simulation's obsolescence decay
is the honest version of this rule: unmeasured value rots.

### 8.3 Pruning as politics

Using the protocol to delete rivals' features: scheduling cuts when a
rival team is absent, setting density thresholds that only their
branches fail, or wiring the tree into a shape only one's own branches
fit. Defences: selection criteria MUST be declared in advance and
applied uniformly; pruning decisions MUST be logged with the density
numbers that justified them; trunk-protection markings (Section 2.5)
MUST be public; appeal SHOULD be possible before the cut, not after.
A pruning log that cannot be shown to the pruned is politics with
extra steps.

### 8.4 Pot-size gaming

Quietly enlarging the pot whenever it binds — raising the target size,
reclassifying size as "platform" or "trunk", exempting favoured
branches — so pruning never triggers and the protocol becomes
`unpruned` with better branding. Defences: pot size and any change to
it MUST be declared and versioned; repotting enlarges the pot only
slightly and at migration cost (Section 4); exempt size MUST be
reported (Section 2.5); `peak_size` and `mean_size` MUST be reported
alongside `final_size` so a tree that was huge all year and pruned for
the photograph is visible.

### 8.5 Metric gaming in general

Optimising `cost_per_value` by rejecting everything hard, or
`value_per_size` by pruning to a stump. Defences: the full ledger
(Section 7.3) is reported together, never a single headline; rejected
and pruned value sit next to delivered value; health floors
(`min_health`) sit next to final health. Any single number from this
protocol, quoted alone, SHOULD be assumed gamed.

### 8.6 Rewrite laundering

Calling a rewrite a "heavy prune" to avoid the rewrite cost and value
loss in the ledger. Section 2.4 defines the boundary; accounting MUST
follow the size of the cut, not its name.

## 9. Honest limits

- **It is a simulation.** Branches, value, health and incidents are
  invented quantities with invented dynamics. The protocol can show
  that a mechanism *can* produce an effect (pruning bounds size;
  repotting resets root binding at a price); it cannot show that any
  real service will benefit, or by how much.
- **Value is the hard part, assumed away.** The model draws value from
  a distribution. Real value measurement is contested, delayed and
  political (Section 8). A pruning rule is only as honest as its
  density numbers.
- **Constants are chosen, not measured.** Arrival rates, decay,
  incident scaling, wiring benefit, repot cost: documented choices,
  not empirical fits. Different defensible constants can flip close
  comparisons. Close results SHOULD be read as "it depends", because
  it does.
- **People are not modelled.** Morale, ownership, the engineer who
  *is* the branch, users who depend on dead wood: absent. Pruning a
  feature someone loves has costs no tick records.
- **The trunk is assumed sound.** If the core architecture is wrong,
  no amount of branch pruning fixes it; that is the rewrite case, and
  sometimes the rewrite baseline is simply right.
- **Small is not always good.** Some services should grow: a platform
  in a land-grab, a standard absorbing its ecosystem. The pot is a
  strategy, not a virtue.
- **Seasons are tidier than reality.** Real demand does not alternate
  politely, and rest that is declared is often rest that is skipped.
- **No security model.** Pruning reduces surface, but this spec says
  nothing about vulnerabilities, and a small tree can still be a
  poisoned one.

## 10. Conformance summary

An implementation conforms if it: bounds size by a declared pot and
prunes lowest current value-density first (Section 2); charges for
wiring, repotting and root pruning (Sections 3–5); alternates declared
seasons (Section 6); measures under the identical-trace, full-ledger,
no-fabrication rules with baselines present (Section 7); logs pruning
decisions against the abuse cases (Section 8); and labels every number
as simulation with its limits stated (Section 9).

## References

- `CONTRACT.md` — binding slice contract for this repository.
- `bench/bench.py` — benchmark grid and `bench/results.json` writer.
- `bin/bonsai` — `demo` / `sim` / `bench` command-line interface.
- The `unpruned` and `rewrite` baselines, defined in `CONTRACT.md`.
