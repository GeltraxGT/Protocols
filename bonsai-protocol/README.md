# Bonsai Protocol

Pruning as architecture: a service kept small by deliberate pruning, wiring
to shape growth, repotting (migration) when roots bind, seasons of growth
and rest, and root pruning of accumulated dependencies — simulated and
benchmarked against unpruned growth and periodic big-bang rewrites.

**Live demo:** https://geltraxgt.github.io/bonsai-protocol/
**Spec:** [SPEC.md](SPEC.md) (RFC-style, explicitly not IETF)
**Contract:** [CONTRACT.md](CONTRACT.md)

![Demo — bonsai policy under feature flood](docs/screenshots/demo.png)

![Shaping over time](docs/screenshots/shaping.gif)

![Unpruned on the same trace — sprawling, health critical](docs/screenshots/unpruned.png)

> Simulation only. Numbers measure the mechanism inside the model, not real
> trees and not real systems. Constants are chosen and documented in
> `bonsai/core.py`; nothing here is fitted to a real codebase.

## The idea

Feature requests arrive as branches, each with a size and a value that
obsolesces as taste shifts. Three policies face the identical seeded trace:

- **Bonsai** — a pot (target size) caps growth. Low value-density requests
  are rejected at the gate; the lowest-density branches are pruned back to
  the pot, cheapest in rest season. Wiring is paid every growth tick to
  shape growth and cut incidents. When roots bind (`root_bound >= 0.85`)
  the tree is repotted: migration cost, a frozen tick, a small value dip,
  a slightly larger pot. Roots (dependencies) are pruned periodically.
  Seasons alternate 8 growth ticks with 4 rest ticks, when growth slows,
  health recovers and pruning is cheaper.
- **Unpruned** — accept everything, never prune. Maintenance is
  superlinear in size; health decays when the care requirement outgrows
  the maintenance budget.
- **Rewrite** — grow unpruned until size/health thresholds trip, then cut
  back to a high-density core: large cost, a quarter of removed value
  lost, health reset. The familiar big-bang rewrite, as a policy.

Rejected and pruned value are counted in full — pruning cannot win by
hiding what it cut.

## Benchmark (real run)

`./bin/bonsai bench` — 3 policies x 5 scenarios x 5 seeds (11, 22, 33, 44,
55), means below; full data in [bench/results.json](bench/results.json).
Identical seeded feature trace and incident luck per scenario+seed.

| scenario | policy | final size | health | delivered | rejected | pruned value | total cost | cost/value | repots/rewrites | incidents |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| steady pressure | bonsai | 86 | 0.980 | 360 | 55 | 49 | 453 | 1.263 | 0 / 0 | 6.2 |
| steady pressure | unpruned | 177 | 0.977 | 415 | 0 | 0 | 583 | 1.392 | 0 / 0 | 9.6 |
| steady pressure | rewrite | 177 | 0.977 | 415 | 0 | 0 | 583 | 1.392 | 0 / 0 | 9.6 |
| feature flood | bonsai | 124 | 0.980 | 2,782 | 969 | 1,825 | 1,168 | **0.420** | 2.0 / 0 | 4.8 |
| feature flood | unpruned | 1,770 | 0.050 | 3,770 | 0 | 0 | 14,546 | 3.857 | 0 / 0 | 55.4 |
| feature flood | rewrite | 237 | 0.972 | 3,007 | 0 | 2,478 | 3,203 | 1.067 | 0 / 5.4 | 10.6 |
| shifting taste | bonsai | 104 | 0.976 | 1,746 | 306 | 465 | 874 | **0.500** | 1.0 / 0 | 5.2 |
| shifting taste | unpruned | 780 | 0.050 | 2,058 | 0 | 0 | 4,511 | 2.191 | 0 / 0 | 35.8 |
| shifting taste | rewrite | 220 | 0.968 | 1,711 | 0 | 391 | 1,924 | 1.125 | 0 / 2.2 | 9.8 |
| maintenance drought | bonsai | 105 | 0.959 | 1,327 | 255 | 599 | 853 | **0.646** | 1.0 / 0 | 6.4 |
| maintenance drought | unpruned | 637 | 0.050 | 1,587 | 0 | 0 | 3,781 | 2.383 | 0 / 0 | 42.6 |
| maintenance drought | rewrite | 160 | 0.655 | 1,326 | 0 | 688 | 1,831 | 1.381 | 0 / 2.4 | 15.0 |
| legacy debt | bonsai | 151 | 0.980 | 1,505 | 256 | 428 | 1,217 | **0.819** | 1.0 / 0 | 8.0 |
| legacy debt | unpruned | 748 | 0.050 | 1,765 | 0 | 0 | 5,210 | 2.964 | 0 / 0 | 47.4 |
| legacy debt | rewrite | 241 | 0.978 | 1,476 | 0 | 506 | 2,049 | 1.403 | 0 / 2.0 | 14.6 |

### Honest reading

- **Bonsai delivers less value than unpruned in every scenario.** Pruning
  is not free growth: under feature flood it rejects 969 and prunes 1,825
  of value, and repots twice with a frozen tick and a dip each time. What
  it buys is size and health: final size 124 vs 1,770, health 0.980 vs
  0.050, cost per delivered value 0.420 vs 3.857.
- **In calm conditions the shaping overhead is hard to justify.** Under
  steady pressure bonsai delivers 360 vs unpruned 415 (−13%) for a modest
  cost-per-value edge (1.263 vs 1.392) that is seed-sensitive — at seed 42
  bonsai's total cost is actually worse (396 vs 380). If nothing is
  pressuring the tree, a gardener is mostly a salary.
- **Rewrite is the middle path and pays for it repeatedly.** It keeps
  health high under flood but needs 5.4 rewrites there, delivers less
  than bonsai under shifting taste, drought and legacy debt despite
  roughly double the cost, and in drought its health still sags to 0.655
  between rewrites. In steady pressure it never triggers and is identical
  to unpruned.
- **Unpruned wins delivered value everywhere and loses everything else**
  once pressure is real: health floors at 0.050 in four of five scenarios
  and incidents run 5–11x the bonsai's. Accepting everything is a value
  strategy only if maintenance is someone else's problem.
- Drought still hurts the bonsai (health 0.959, and it must still reject
  255 of value): pruning reduces the care bill, it does not abolish it.

## Run it

```sh
./bin/bonsai demo                                  # all policies, one trace
./bin/bonsai sim --policy bonsai --scenario feature_flood --seed 42
./bin/bonsai bench                                 # rewrites bench/results.json
python3 -m unittest discover -s tests -v           # 50 tests
```

Python 3.10+ standard library only. Exit codes: 0 success, 2 usage or
refusal (bench/CLI refuse rather than fabricate if the core is absent),
1 error.

## Layout

- `bonsai/core.py` — scenarios, constants, branch/obsolescence model, trace
- `bonsai/sim.py` — `run_simulation(policy, scenario, seed)`
- `SPEC.md` — protocol spec, abuse cases, measurement rules, limits
- `bench/bench.py`, `bench/results.json` — benchmark and its real output
- `bin/bonsai` — CLI
- `web/` — in-browser simulation (same seeded-trace idea, mirrored rules;
  the Python benchmark is authoritative)
- `tests/` — core, bench/CLI, demo and scaffold tests

## Honest limits

Toy tick simulation with invented constants: arrival rates, value/size
distributions, obsolescence, maintenance superlinearity, incident rates
and every bonsai cost are chosen, not measured. Value density is assumed
knowable at pruning time — in real systems it is the contested question,
and the SPEC's abuse section (value lying, pruning as politics) is
discussed, not solved. One tree, no forest: interactions between services,
team skill, and migration risk beyond a frozen tick are unmodelled. The
demo mirrors the rules in miniature; its numbers will not match the
Python benchmark exactly.

Future work: learned/estimated value density with error, pruning budgets
as a team-level resource, multi-tree forests with shared gardeners, a
second implementation against the SPEC.

MIT licence. Crazy slate 8 — signals and slow systems.
