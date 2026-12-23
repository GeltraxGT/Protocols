# Periscope Protocol — Specification

> **RESEARCH TOY — simulation only. Not a sensing product, not a surveillance
> system, and not advice for evading detection in the real world.** All
> entities, watchers, targets, and exposures below are abstract ticks and
> sectors in a seeded simulation. Numbers produced by this repository
> describe the toy model only.

```
Status:       Experimental / research toy. NOT an IETF document, NOT an
              RFC in the IETF sense, not submitted to any standards body,
              and carrying no interoperability promise whatsoever.
              The RFC-style layout is used only because it is a clear
              way to write a state machine down.
Version:      0.1 (slice B, against CONTRACT.md)
Companions:   CONTRACT.md (binding slice contract), bench/bench.py,
              bin/periscope
```

## Abstract

A hidden observer sits behind an obstacle. A periscope — a mast with
mirrors — can be raised so a narrow field of view is relayed over or
around the obstacle. Raising the mast buys coverage of bearings the
observer cannot otherwise see, and costs exposure: while the mast is up,
watchers may spot the mast itself or the glint off its optics. Sweeping
the mast across bearings trades dwell time per bearing against total
coverage. Brief peeks ("dips" up and down) trade freshness of the picture
for stealth. A direct sensor sees wide and instantly, but must expose
itself to do so — or, where the obstacle blocks line of sight, cannot see
at all. A fixed mirror is always up and always narrow: an ablation that
isolates what scheduling buys.

This document specifies the mast state machine, the sweep schedule, the
exposure model, the measurement rules a benchmark must follow, the abuse
cases the model must not silently reward, and the honest limits of the
whole exercise.

## 1. Terminology

The key words MUST, MUST NOT, SHOULD, and MAY are used in their ordinary
English sense here (this is not an IETF document, so RFC 2119 does not
apply by reference; the intent is the same plain meaning).

- **Observer**: the hidden party. Never directly visible in the model
  except through the mast.
- **Mast**: the raised periscope. The only part of the observer that can
  be spotted.
- **Bearing / sector**: the world around the obstacle is divided into
  discrete angular sectors. A target event occurs in exactly one sector.
- **Field of view (FoV)**: the set of sectors visible in one tick. For a
  periscope it is narrow (one or a few adjacent sectors); for a direct
  sensor it is wide, minus whatever the obstacle occludes.
- **Target event**: something worth observing, appearing in a sector for
  a bounded lifetime, possibly moving between sectors. Identical seeded
  demand is replayed to every policy.
- **Watcher**: an abstract detector scanning for a raised mast. Watchers
  have a scan cadence and a per-tick chance to spot a mast that is up,
  scaled by conditions (notably glint).
- **Tick**: the discrete time unit. Everything — raising, sweeping,
  spotting, staleness — is counted in ticks.
- **Exposure tick**: a tick in which the mast is up (or the direct sensor
  is exposed). **Spotted**: a watcher detection event.
- **Coverage**: fraction of target events observed at least once while
  alive.
- **Detection latency**: ticks from a target event appearing to its first
  observation (unobserved events are excluded from the mean and counted
  in coverage instead — see §6).
- **Freshness / staleness**: age, in ticks, of the most recent observation
  of each sector, averaged; or equivalently time since last look. A
  picture can be complete and stale, or fresh and narrow.
- **Sweep**: one pass of the FoV across a scheduled set of bearings.
  **Peek / dip**: a short raise–look–lower cycle.

## 2. Mast states

The mast is a finite state machine. A conforming implementation MUST
model at least these states and MUST NOT observe through the periscope
in any state other than `UP_SWEEPING` / `UP_DWELL` (or their peek
equivalent):

```
                 raise                sweep step
  ┌────────┐  ───────────►  ┌────────────┐ ───────┐
  │  DOWN  │                │  RAISING   │        ▼
  └────────┘                └────────────┘  ┌────────────┐
      ▲                                     │ UP_SWEEPING│◄─┐
      │ lower done                          └────────────┘  │ dwell
  ┌────────┐  ◄───────────  ┌────────────┐        │         │ expires
  │LOWERING│                │  UP_DWELL  │ ───────┘         │
  └────────┘                └────────────┘ ─────────────────┘
      ▲                            │
      └──────── lower ─────────────┘
  Any UP_* state ──spotted──► SPOTTED (terminal for that raise;
                               policy MAY lower and retry after a
                               cooldown, which MUST be counted)
```

- `DOWN`: mast fully lowered. Zero coverage through the periscope, zero
  exposure. The picture only gets staler.
- `RAISING` / `LOWERING`: transition ticks. The mast is partially
  exposed (implementations SHOULD count transition ticks as exposure,
  possibly at reduced weight, and MUST say which) and MUST NOT yet /
  any longer deliver full-FoV observations. Transitions are not free:
  a policy that peeks every tick pays raise+lower overhead every tick.
- `UP_SWEEPING`: mast up, FoV moving between bearings. Exposure accrues
  every tick.
- `UP_DWELL`: mast up, FoV held on one bearing. Exposure accrues every
  tick; dwell buys a better chance to catch short-lived events on that
  bearing at the price of neglecting others.
- `SPOTTED`: a watcher has detected the mast. The implementation MUST
  record the event (spotted count, tick, scenario conditions). What
  happens next is a policy choice — immediate lower, cooldown, abort —
  but it MUST be explicit and its cost MUST appear in the metrics. A
  model in which being spotted costs nothing is non-conforming in
  spirit even if the code runs.

The direct sensor has no mast; its analogue of `UP_*` is `EXPOSED`, and
its analogue of `DOWN` is blind-behind-the-obstacle. The fixed mirror
is permanently `UP_DWELL` on one bearing: maximal simplicity, constant
exposure, narrow coverage. Both are baselines, not proposals.

## 3. Policies under test

All policies face identical seeded demand per (scenario, seed):

| Policy | Behaviour |
|---|---|
| `periscope` | Scheduled cycles: raise, sweep the bearing schedule with a dwell per bearing, lower, wait, repeat. |
| `periscope_peek` | Short, frequent peeks with a narrow sweep: lower exposure per look, staler picture between peeks, more transition overhead. |
| `direct` | Exposed wide sensor: full view where line of sight allows, blind where the obstacle blocks, exposed whenever it looks. |
| `fixed_mirror` | Always-up fixed narrow view (ablation: what scheduling and sweeping add over a dumb mirror). |

A policy MUST NOT use knowledge it could not have: no peeking at future
target events, no knowing watcher scan phase unless the scenario grants
it, no observing while `DOWN`. Cheating policies invalidate the
benchmark, however good their numbers look.

## 4. Sweep schedule

A sweep schedule is an ordered list of (bearing, dwell_ticks) stops,
repeated per raise cycle, possibly rotated or reversed between cycles
to avoid a predictable blind phase.

- **Coverage vs dwell**: with `B` bearings, dwell `d`, and sweep step
  cost `s`, one full sweep takes about `B·(d+s)` ticks. Events shorter
  than the revisit interval on their bearing can be missed entirely;
  the schedule MUST be reported alongside results, because "coverage"
  without the revisit interval is meaningless.
- **Revisit interval** per bearing is the quantity that bounds latency
  and staleness. Implementations SHOULD report it or make it derivable.
- **Peek schedules** cover a subset of bearings per raise and rotate the
  subset, so every bearing is revisited over several peeks. The subset
  size is the stealth/coverage knob.
- **Predictability**: a perfectly periodic sweep has a phase an adversary
  could exploit (act just after the FoV passes). Seeded jitter in dwell
  or start bearing MAY be used; if used, the jitter MUST come from the
  run's seed so results stay reproducible. This toy does not model an
  adaptive adversary; §8 says so plainly.
- **Lowering between sweeps** resets exposure accumulation only in the
  sense that no new exposure ticks accrue while down. It does not erase
  past spotted events.

## 5. Exposure model

Exposure is the price of looking. The model is deliberately simple and
MUST be stated, not implied:

1. Each tick in an `UP_*` (or `EXPOSED`) state is one exposure tick.
   Transition ticks count as specified in §2.
2. Each watcher independently spots an up mast in a tick with
   probability `p`, where `p` grows with watcher count, watcher scan
   cadence, and a conditions multiplier — the `glint` scenario raises
   the multiplier (bright conditions, optics flashing), `watchful`
   raises watcher count/cadence.
3. Spotted events are counted, and exposure ticks are counted, as
   separate metrics: a policy can be lucky (many exposure ticks, never
   spotted) or unlucky. Reporting only one of the two hides that.
4. The direct sensor's exposure is not comparable tick-for-tick with a
   mast's — a whole sensor is easier to spot than a mast tip — so any
   per-tick probability difference MUST be declared in the scenario
   definition, not buried in policy code.
5. There is no "stealth while up" free lunch: if a policy observes, it
   is exposed that tick. Any exception (e.g. a peek shorter than a
   watcher scan period) MUST fall out of the cadence arithmetic, not
   be hard-coded as immunity.

## 6. Measurement rules

Benchmarks (`bench/bench.py` → `bench/results.json`) MUST:

- Run every policy × scenario pair on identical seeded demand, over
  multiple seeds, and report per-seed raw metrics plus aggregates
  (mean at minimum). Single-seed results MUST NOT be presented as
  findings.
- Report, per run: coverage, detection latency, exposure ticks,
  spotted count, freshness/staleness, and sweep count. Extra metrics
  MAY be added; these MUST NOT be dropped because they look bad.
- Publish honest losses. If `direct` wins in `open`, if `fixed_mirror`
  embarrasses the scheduled periscope somewhere, if peeking is worse
  than useless under `glint` — that goes in the results and the README,
  not in a drawer.
- Refuse to fabricate: if the core simulation package is absent, the
  benchmark MUST exit non-zero (exit code 2, "core absent") and MUST
  NOT write a results file with invented numbers. The CLI follows the
  same rule (§7).
- Be reproducible: same code + same seeds ⇒ same `results.json`
  (modulo a timestamp field, which MUST be labelled as such).
- State the scenario parameters (obstruction, watcher count/cadence,
  target rate/speed, glint multiplier) in or alongside the results, so
  a reader can tell a hard scenario from a broken policy.

Scenarios (from CONTRACT.md): `open` (little obstruction — direct's home
turf), `obstructed` (direct mostly blind — the periscope's reason to
exist), `watchful` (many watchers), `busy` (many fast targets),
`sparse` (rare targets — long down-times may win), `glint` (bright
conditions, exposure risk high).

Latency and staleness definitions MUST handle unobserved events honestly:
excluding them from a latency mean while also reporting coverage is
acceptable; silently treating unobserved as zero latency is not.

## 7. CLI

`bin/periscope` provides three subcommands:

- `demo` — a small narrated run (one policy/scenario/seed, counters in
  words). For humans checking the toy works.
- `bench` — run the full benchmark matrix and write `bench/results.json`.
- `sim` — one run with selectable `--policy`, `--scenario`, `--seed`,
  printing the metric dict as JSON.

Exit codes: `0` success; `2` core simulation absent (refusal, nothing
fabricated); `1` usage or runtime error. `--help` exits `0`.

## 8. Abuse and adversarial cases

The model MUST NOT silently reward these; where the toy cannot defend,
it MUST say so:

- **Decoy masts**: raising fake masts to draw watcher attention. In this
  toy there is one mast and no watcher attention budget, so decoys are
  out of scope — a policy MUST NOT claim decoy benefits the model does
  not simulate. If decoys are ever added, watcher attention MUST become
  a finite resource and decoy exposure MUST be charged to the policy.
- **Watcher flooding**: overwhelming watchers with so many simultaneous
  stimuli that detections are dropped. Not modelled: watchers here spot
  independently with no queue. Results MUST NOT be read as evidence
  about flooding, in either direction.
- **Glint spoofing**: flashing false glints to desensitise watchers or
  trigger false alarms until real glints are ignored. Not modelled:
  watchers have no alarm-fatigue state. The `glint` scenario only raises
  the spot probability; it says nothing about spoofing.
- **Schedule exploitation**: an adversary timing actions to the sweep's
  blind phase (§4). Not modelled — targets are seeded demand, not
  adversaries. A predictable schedule's real-world cost is therefore
  understated here.
- **Metric gaming**: e.g. staying down forever for zero exposure (and
  zero coverage), or reporting latency only over observed events while
  hiding coverage. §6's mandatory metric set exists precisely to make
  these visible rather than forbidden.

## 9. Honest limits

- This is a discrete-sector, discrete-tick abstraction. Real optics,
  terrain, weather, watcher behaviour, and human factors are absent;
  nothing here transfers quantitatively to any real sensor or mast.
- Watchers are memoryless coin flips with a cadence. Real detection is
  cumulative, correlated, and adaptive; the toy understates a patient
  watcher's advantage and overstates the value of brief peeks against
  one.
- Targets do not react to being observed or to the sweep schedule.
- "Spotted" has no consequence beyond what the policy chooses to impose
  on itself (lower/cooldown). The real cost of detection is outside the
  model, so exposure numbers are relative comparisons between policies,
  not risk estimates.
- The direct sensor's blindness is a scenario parameter, not physics.
  In `open`, expect direct to win on coverage and latency and lose on
  exposure; that is the honest shape of the trade, not a bug.
- Small seed counts mean wide error bars. Aggregates are means over the
  stated seeds; treat small differences as noise.

## 10. Security considerations

None, in the network sense: there is no protocol on any wire, no
credentials, no user data. The only "security" content is the abuse
analysis in §8, which is about not fooling ourselves with the toy. This
repository MUST NOT be presented as guidance for covert observation of
real people or places.

## Appendix A. Metric dictionary

| Metric | Unit | Better |
|---|---|---|
| coverage | fraction of target events observed, 0–1 | higher |
| detection latency | ticks, appearance → first observation | lower |
| exposure ticks | ticks mast up / sensor exposed | lower |
| spotted count | watcher detection events | lower |
| staleness | ticks since last look, averaged | lower |
| sweep count | completed sweeps (or peeks) | context only |
