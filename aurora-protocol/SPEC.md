# Aurora Protocol Specification

```
Aurora Protocol                                          Experimental
Research Toy / Simulation                          December 2026

        Aurora-Aware Degraded-Mode Communication
        Under Simulated Geomagnetic Storm Conditions
```

## Status of This Document

This document is written in the style of an RFC for readability. It is
**not an IETF RFC**, has not been reviewed, adopted, or published by the
IETF, has no RFC number, and creates no Internet standard. No IETF working
group, stream, or consensus process is involved.

This specification describes a research toy and simulation. It does not
describe a deployable communications protocol, a space-weather forecasting
system, or a safety-critical system. Implementations of this document are
for experimentation and measurement inside the accompanying simulation.

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT",
"SHOULD", "SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" in this
document are to be interpreted as described in RFC 2119 / RFC 8174 when,
and only when, they appear in all capitals. Borrowing that convention does
not make this document an IETF publication.

## Abstract

Geomagnetic storms can degrade radio links and satellite-navigation (GPS)
fixes. Aurora visibility is a visible, but lagging, noisy, and
weather-dependent, signal associated with storm intensity. The Aurora
Protocol is a simulated policy shape: forecast a storm, corroborate it
with an aurora-visibility signal, and switch traffic handling into degraded
modes — lower rate, redundancy / forward error correction (FEC),
store-and-forward deferral of bulk traffic, and priority traffic first —
instead of naively transmitting at full rate and retrying. This document
specifies the simulated storm and Kp-like index, link degradation, aurora
signal semantics, forecast semantics, degraded modes, measurement rules,
abuse cases, and the honest limits of the model.

## Table of Contents

1. Introduction
2. Terminology
3. System Model
4. Storm Process and Kp-Like Index
5. Link Degradation Model
6. Aurora Visibility Signal
7. Forecast Signal
8. Traffic Classes
9. Degraded Modes and Policy Behaviour
10. Reference Policies and Ablations
11. Scenarios
12. Measurement Rules
13. Command-Line and Benchmark Interfaces
14. Abuse and Security Considerations
15. Honest Limits
16. IANA Considerations
17. References

## 1. Introduction

A naive sender treats a geomagnetic storm as ordinary packet loss: it keeps
sending at full rate and retries. During a severe simulated storm that
wastes the scarce successful transmissions on bulk traffic, inflates
retransmissions, and starves priority traffic.

An aurora-aware sender treats storm information as a control signal. A
forecast gives lead time; aurora visibility gives independent, if imperfect,
corroboration that a storm is actually present. On that evidence the sender
enters a degraded mode before or during the storm, protects priority
traffic, and defers bulk traffic until recovery.

The research question is narrow and falsifiable inside the simulation: on
identical seeded storm and demand traces, does acting on forecast plus
aurora signals deliver more priority traffic, with acceptable latency and
overhead, than naive full-rate retry — and how much of any gain survives
false alarms, cloud cover, and back-to-back storms? Losses are results, not
embarrassments to be hidden (see Section 12).

## 2. Terminology

- **Tick**: one discrete simulation step. All durations, latencies, lead
  times, and lags are expressed in ticks unless stated otherwise. A tick has
  no claimed correspondence to a real-world second or minute.
- **Kp-like index**: a simulated scalar in the range 0–9, modelled loosely
  on the planetary K-index scale. It is a simulation variable, not a
  measurement of the real geomagnetic field.
- **Regime**: one of `quiet`, `building`, `storm`, or `recovery`, the
  discrete phase of the simulated storm process.
- **Aurora signal**: a simulated observation of aurora visibility. It is
  noisy, cloud-obscured, and lagging (Section 6).
- **Forecast signal**: a simulated prediction that a storm is coming, with
  lead time and false alarms (Section 7).
- **Degraded mode**: a traffic-handling mode entered in response to storm
  evidence (Section 9).
- **Priority traffic**: traffic whose timely delivery is the primary metric.
- **Bulk traffic**: deferrable traffic that SHOULD yield to priority traffic
  in degraded modes.
- **Trace**: the complete seeded sequence of storm states, link outcomes,
  signals, and demand for one run. Policies compared in one benchmark MUST
  see identical traces (Section 12).
- **Oracle**: a policy with perfect storm knowledge, used only as a labelled
  upper bound. An oracle result MUST NOT be presented as achievable.

## 3. System Model

The simulation contains:

1. A seeded storm process producing a regime and Kp-like index per tick.
2. A link model mapping Kp-like index to radio packet success / latency and
   GPS-fix availability.
3. Two imperfect signals: aurora visibility and forecast.
4. A demand process producing priority and bulk packets.
5. A policy that, per tick, decides rate, redundancy, deferral, and
   ordering, based only on the signals that policy is allowed to see.
6. Accounting that records every metric in Section 12.2 explicitly.

A policy MUST NOT read future storm state, the trace digest, another
policy's results, or the random seed to make decisions. The only exception
is the `oracle` policy, which is labelled an upper bound wherever reported.

All coupling constants in the model — how strongly Kp degrades a link, how
noisy aurora visibility is, how often forecasts false-alarm — are invented
for the simulation (Section 15). The shapes and monotonicity in this
specification are normative for the toy; exact numeric constants live in
the core implementation and MUST be reported or discoverable with any
published result, not treated as physical constants.

## 4. Storm Process and Kp-Like Index

### 4.1 Regimes

The storm process is a seeded regime process with four regimes:

- `quiet`: low Kp-like index; links behave nominally.
- `building`: Kp-like index rises toward storm levels.
- `storm`: Kp-like index is high; links are degraded.
- `recovery`: Kp-like index falls back toward quiet levels.

Regime transitions MUST be driven by the seeded random process so that a
given seed reproduces the same storm trace exactly. A scenario (Section 11)
parameterises regime timing and intensity; it MUST NOT hand-edit individual
link outcomes per policy.

### 4.2 Kp-Like Index

- The Kp-like index MUST remain within [0, 9].
- Higher values MUST mean worse simulated geomagnetic conditions: link
  success and GPS availability are non-increasing in Kp-like index, and
  latency is non-decreasing, all else equal.
- The index SHOULD move smoothly enough that `building` and `recovery` are
  distinguishable from instantaneous jumps, except where a scenario
  deliberately models a sudden onset.
- The index is not the real Kp index. It MUST NOT be compared numerically
  with observed Kp values from any real observatory or agency.

## 5. Link Degradation Model

### 5.1 Radio Link

For each attempted packet transmission, the link model determines success
or failure and a latency. As the Kp-like index rises:

- packet success probability MUST NOT increase;
- expected latency MUST NOT decrease;
- retransmissions therefore become more likely for a retrying policy.

A policy MAY counter degradation with lower rate and redundancy / FEC
(Section 9). Redundancy is not free: every redundant byte MUST be counted in
`bytes_sent` (Section 12.2), so a policy cannot buy delivery with uncounted
overhead.

### 5.2 GPS-Fix Availability

GPS-fix availability is the probability, or realised fraction of ticks, in
which a usable fix exists. It MUST degrade (non-increasing) as the Kp-like
index rises. A policy that needs position or time during an outage SHOULD
model holdover explicitly — for example, carrying the last fix with growing
uncertainty — rather than silently assuming a fix. `gps_availability` MUST
be reported so that a policy cannot appear unaffected by an outage it
merely ignored.

## 6. Aurora Visibility Signal

The aurora signal is the protocol's namesake and its weakest instrument. Its
semantics are deliberately unfavourable:

- **Lagging**: visibility responds to storm intensity with a lag. It
  corroborates a storm that is already affecting links; it does not predict
  one.
- **Noisy**: even under a clear sky, observed visibility is a noisy function
  of storm intensity. Bright aurora does not prove a specific Kp-like value,
  and faint aurora does not prove quiet conditions.
- **Cloud-obscured**: cloud cover can hide aurora entirely during a severe
  storm. Absence of the signal MUST NOT be interpreted as absence of a
  storm. The `cloudy` scenario exists to punish policies that do.
- **Weather- and site-dependent in reality**: the simulation abstracts this
  into noise and obscuration; see Section 15.

A conforming aurora-aware policy SHOULD treat aurora visibility as
corroborating evidence combined with the forecast, not as a sole trigger,
except in the `aurora_only` ablation, whose purpose is to measure exactly
how much that sole-trigger design loses.

## 7. Forecast Signal

The forecast signal predicts storm onset or intensity with:

- **Lead time**: warning arrives some ticks before the storm regime, giving
  the policy time to enter a degraded mode, flush or defer bulk queues, and
  protect priority traffic in advance.
- **False alarms**: some forecasts are not followed by a storm. Acting on
  them costs throughput and adds latency for no benefit; those costs MUST be
  visible as `false_degrades` and in the `false_alarm` scenario results.
- **Misses**: a storm MAY arrive without a useful forecast. The aurora
  signal and observed link degradation are the fallback evidence.

A policy SHOULD require stronger evidence for more expensive degraded modes
(Section 9), so that a single weak forecast does not trigger full
store-and-forward deferral. Forecast skill parameters are invented
simulation constants (Section 15) and MUST NOT be quoted as real forecast
performance.

## 8. Traffic Classes

Demand consists of at least two classes:

- **Priority**: small, latency-sensitive traffic whose delivery is the
  primary objective (`priority_delivery`).
- **Bulk**: larger, deferrable traffic that SHOULD be deferred, rate-limited,
  or sent with less redundancy during degraded modes.

Class assignment is part of the demand trace and MUST be identical across
policies. A policy MUST NOT reclassify bulk traffic as priority to inflate
`priority_delivery`; priority inflation is an abuse case (Section 14.3), and
accounting MUST be able to detect it by construction.

## 9. Degraded Modes and Policy Behaviour

### 9.1 Modes

An aurora-aware policy operates in one of four modes:

- **D0 Normal**: full rate, normal redundancy, all classes sent in order.
- **D1 Watch**: forecast evidence of a possible storm. The policy MAY
  pre-position: stop admitting new bulk transfers, raise redundancy slightly
  for priority traffic, and prepare store-and-forward queues. D1 SHOULD be
  cheap, because false alarms land here first.
- **D2 Degraded**: storm corroborated by forecast plus aurora signal, or by
  observed link degradation. Lower rate, FEC / redundancy for priority
  traffic, bulk traffic deferred or strictly rate-limited, priority traffic
  sent first.
- **D3 Severe / Store-and-Forward**: severe storm evidence. Only priority
  traffic is attempted, with maximum redundancy; bulk traffic is stored for
  post-recovery delivery. GPS-dependent behaviour uses holdover with stated
  uncertainty.

### 9.2 Entry, Exit, and Hysteresis

- Entry to D2 or D3 SHOULD require corroboration (for example forecast plus
  aurora signal, or either signal plus observed degradation), not one weak
  signal alone — except in ablations designed to test that.
- Exit SHOULD use hysteresis: the policy leaves a degraded mode only after
  evidence has stayed below the entry threshold for some ticks, so it does
  not flap between modes on noisy aurora observations.
- Every tick spent in D1–D3 counts toward `degraded_ticks`. Ticks degraded
  while the true regime is `quiet` with no storm following within the
  scenario's accounting window count toward `false_degrades`. Both MUST be
  reported; a policy that is always degraded is not clever, it is just slow,
  and the metrics MUST make that visible.
- Deferred bulk traffic is not dropped traffic. When recovery comes, stored
  traffic SHOULD be delivered and its full latency, including deferral, MUST
  be counted in `mean_latency`.

### 9.3 What Degraded Modes Must Not Do

- A degraded mode MUST NOT discard priority traffic to save bytes.
- A degraded mode MUST NOT claim delivery for stored traffic before it is
  actually delivered.
- Redundancy MUST NOT be excluded from `bytes_sent`.
- A policy MUST NOT use oracle knowledge unless it is the labelled `oracle`
  policy.

## 10. Reference Policies and Ablations

Every benchmark MUST include, on identical seeded traces:

- `naive`: always full rate, retry on failure, no storm awareness. The
  baseline to beat.
- `aurora_aware`: forecast plus aurora signal driving the degraded modes of
  Section 9.
- `oracle`: perfect storm knowledge; a labelled upper bound on what storm
  awareness could buy, never an achievable result.
- `aurora_only`: ablation using the visible aurora signal only, no forecast.
  It measures the value of lead time and the cost of lag plus cloud cover.

Additional policies MAY be added, but these four MUST NOT be removed from a
published benchmark, because removing the baseline, the bound, or the
ablation would make the headline number uninterpretable.

## 11. Scenarios

Every benchmark MUST include these scenarios:

- `quiet`: no storm. Measures the standing cost of storm awareness; an
  aurora-aware policy that loses here is paying for insurance it never uses.
- `moderate_storm`: a storm strong enough to degrade links materially.
- `severe_storm`: a storm in which naive full-rate retry is expected to
  waste most transmissions.
- `false_alarm`: forecast warns, no storm follows. Measures `false_degrades`
  and unnecessary deferral.
- `back_to_back`: two storms separated by a short recovery. Tests hysteresis
  and whether stored bulk traffic floods the recovery window.
- `cloudy`: a storm with the aurora signal obscured. Tests over-reliance on
  the visible signal; `aurora_only` is expected to suffer most.

Scenarios parameterise the storm, signal, and demand processes. They MUST
NOT be tuned per policy.

## 12. Measurement Rules

### 12.1 Fairness

- Policies in one benchmark MUST run on identical seeded storm, signal, and
  demand traces. The benchmark SHOULD emit a trace digest per seed/scenario
  so a reader can verify the traces matched.
- `run_benchmark(seeds, scenarios)` MUST be deterministic: the same inputs
  produce byte-identical metrics output. Any nondeterminism is a bug, not a
  result.
- Results MUST be reported for every scenario in Section 11 and every
  policy in Section 10, including scenarios where `aurora_aware` loses.
  Cherry-picking seeds or scenarios MUST NOT be done; if a subset is shown,
  the full result set MUST be available alongside it.
- Seed count and scenario list MUST accompany any quoted number.

### 12.2 Metrics

Metrics are JSON-serialisable and MUST include at least:

- `delivery_rate`: delivered packets / offered packets, all classes.
  Offered means generated by the demand trace, not admitted by the policy,
  so deferral cannot shrink the denominator.
- `priority_delivery`: delivered priority packets / offered priority
  packets. The primary metric.
- `mean_latency`: mean ticks from packet generation to delivery, over
  delivered packets. Undelivered packets are censored from this mean, which
  is why it MUST always be read next to `delivery_rate`; a policy that
  delivers only easy packets quickly has not won.
- `bytes_sent`: total bytes transmitted, including retransmissions and FEC /
  redundancy overhead.
- `retransmissions`: count of repeat transmissions of already-attempted
  packets.
- `gps_availability`: fraction of ticks with a usable GPS fix.
- `degraded_ticks`: ticks spent in degraded modes D1–D3.
- `false_degrades`: degraded ticks (or episodes, if so labelled) in which no
  storm was present or followed within the accounting window.

Accounting MUST be explicit: every offered packet is delivered, stored,
dropped, or still queued at trace end, and those categories MUST sum to the
offered count. A benchmark that cannot account for its packets MUST NOT
publish delivery numbers.

### 12.3 Generated Results

`bench/results.json` MUST be generated only by running the real core
implementation (`bench/bench.py`, Section 13). It MUST NOT be hand-written,
estimated, or copied from a previous run with different code. If the core
is absent, the benchmark MUST refuse (exit code 2) and MUST NOT write a
results file. A placeholder results file, if one is ever committed, MUST be
clearly marked as a placeholder with no numbers presented as measurements;
the preferred state before integration is no `results.json` at all.

## 13. Command-Line and Benchmark Interfaces

### 13.1 `bin/aurora`

The command-line interface provides three subcommands:

```
aurora demo [--seed N] [--scenario NAME]
aurora bench [--seeds N] [--output PATH]
aurora sim [--seed N] [--scenario NAME]
```

- `demo`: run one small seeded simulation and print a human-readable
  summary.
- `bench`: run the full benchmark (all scenarios, Section 11) and write
  `bench/results.json` (or `--output PATH`), printing a summary.
- `sim`: run one seeded scenario and print the metrics as JSON.

Exit codes are part of the interface:

- `0`: success, including `--help`.
- `2`: refusal — the core simulation (`aurora` package / `run_benchmark`)
  is absent or incompatible, so no honest result can be produced. The CLI
  MUST print the reason to standard error and MUST NOT fabricate output.
- `1`: usage error (unknown subcommand, unknown option, invalid scenario or
  seed) or a runtime failure in the core.

### 13.2 `bench/bench.py`

`bench/bench.py` is the benchmark generator. It imports the real core,
runs `run_benchmark` over its seed set and all scenarios, and writes
`bench/results.json`. If the core is absent or lacks `run_benchmark`, it
MUST exit with code 2, print the reason to standard error, and MUST NOT
create or overwrite a results file. It MUST never fabricate, interpolate,
or reuse stale numbers.

## 14. Abuse and Security Considerations

This is a simulation, but the policy shape has recognisable abuse cases if
anyone mistook it for a real protocol. They are specified so the simulation
can model or at least name them.

### 14.1 Signal Spoofing

An attacker who can fake an aurora-visibility observation (a bright light, a
forged sensor feed) could push a victim into D2/D3, throttling its traffic
at will — a denial of service that costs the attacker almost nothing.
Mitigations modelled or recommended: require corroboration across
independent signals before expensive modes (Section 9.2), cap time in
degraded modes without observed link degradation, and treat any single
sensor as untrusted input. Conversely, hiding a real signal (the `cloudy`
case, done deliberately) keeps a victim at full rate into a storm.

### 14.2 Forecast Gaming

If forecasts come from a third party, a dishonest or captured forecaster
can issue false alarms to degrade competitors, or withhold warnings to
expose them. A consumer of forecasts SHOULD track realised forecast skill
(hit rate, false-alarm rate) over time and discount a forecaster whose
alarms do not verify, rather than obeying alarms blindly. Benchmarks MUST
include the `false_alarm` scenario so the cost of obeying a bad forecast is
measured, not assumed away.

### 14.3 Priority Inflation

If priority traffic gets protected treatment, every sender is incentivised
to label everything priority, at which point priority means nothing and the
degraded mode protects bulk traffic at priority prices. Mitigations: class
assignment by the demand trace, not the sender (Section 8); per-sender
priority quotas or budgets; accounting that exposes a sender whose priority
fraction grows. A benchmark MUST NOT let a policy reclassify traffic.

### 14.4 Metric Gaming

Beyond the three cases above, a policy could game the metrics themselves:
delivering only easy packets (exposed by reading `mean_latency` next to
`delivery_rate`), excluding redundancy from `bytes_sent` (forbidden in
Sections 5.1 and 9.3), shrinking the offered denominator by refusing bulk
admission (forbidden in Section 12.2), or tuning to published seeds
(countered by reporting seed sets and re-running on fresh seeds). The
measurement rules exist because every one of these is easier than actually
delivering priority traffic through a storm.

## 15. Honest Limits

- **Invented coupling constants.** How strongly the Kp-like index degrades
  radio success, latency, and GPS availability; how noisy, lagging, and
  cloud-obscured aurora visibility is; forecast lead time and false-alarm
  rate — all are invented for the toy. They are plausible in shape
  (monotone degradation, lagging proxy, imperfect forecast) and arbitrary in
  magnitude. No number from this simulation estimates a real link budget,
  a real outage probability, or a real delivery rate.
- **Real space-weather forecasting is NOAA/SWPC territory.** Operational
  geomagnetic storm watches, warnings, Kp forecasts, and aurora forecasts
  are produced by agencies such as NOAA's Space Weather Prediction Center
  (SWPC) from real solar and magnetometer observations. This simulation
  neither uses nor competes with that data, and its "forecast" is a seeded
  random process with invented skill.
- **Aurora is a lagging proxy.** Real aurora visibility depends on latitude,
  local time, season, moonlight, light pollution, and cloud cover, and it
  indicates geomagnetic activity that is already under way. It is, at best,
  corroboration — which is exactly the weak role Section 6 gives it. Any
  version of this idea that needs aurora to be a leading indicator is wrong
  on the physics before it is wrong on the engineering.
- **Clouds hide it.** The `cloudy` scenario is not an edge case; for many
  sites it is the common case. A design that only works under clear skies
  does not work.
- **No real radio, GPS, or network is modelled.** There is no ionospheric
  physics, no frequency dependence, no antenna, no constellation geometry,
  no routing. "Degraded mode" here is a queueing and redundancy policy over
  an abstract loss process.
- **The oracle is fiction.** It bounds the value of perfect knowledge inside
  the toy. It says nothing about attainable performance anywhere else.

## 16. IANA Considerations

None. This document requests no IANA actions, allocates no code points,
registers no protocol numbers, and — not being an IETF document — could not
do so if it tried.

## 17. References

Informative only; nothing in this simulation depends on these texts, and no
text from them is reproduced here.

- RFC 2119, "Key words for use in RFCs to Indicate Requirement Levels".
- RFC 8174, "Ambiguity of Uppercase vs Lowercase in RFC 2119 Key Words".
- NOAA Space Weather Prediction Center (SWPC): operational space-weather
  forecasts, geomagnetic storm scales, and aurora forecasts. The real
  thing, for contrast with Section 15.
- The planetary K-index (Kp) scale, 0–9, as maintained from magnetometer
  observatories: the loose inspiration for the Kp-like index of Section 4.2.
