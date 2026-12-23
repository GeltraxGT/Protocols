"""Seeded comparison: visible beads vs an invisible binary register.

Research toy / simulation. The workload (tasks and fault schedule) is
generated from ``(seed, scenario)`` only, so every policy faces identical
arithmetic and the same predetermined fault events; only the mechanism
that executes / suffers them differs.

Policies
--------
- ``soroban``: visible canonical beads. No redundant representation, so
  a bead slip always lands in a valid digit and position cannot reveal
  it. State *can* be re-read by an auditor (see ``audit`` scenario).
- ``suanpan``: visible redundant beads plus a position check after
  every operation. A slip into a non-canonical form is detected and the
  last operation is redone from its pre-operation snapshot; that costs
  the check scan on every operation and correction bead moves when a
  slip is caught. Slips between canonical forms are still missed.
- ``register``: invisible binary register machine. An operation costs
  one native op / tick per 32-bit word touched (multiplication: three
  ticks per word pair), so it wins throughput by a wide margin -- that
  is the honest expectation, beads are not competing on speed. Its
  fault is a bit flip, and because the state is not visible there is no
  position check and no intermediate audit checkpoint; only the final
  output exists. (A real machine could log state; this model is the
  contract's "invisible register" premise, stated plainly.)

Scenarios
---------
- ``addition_chain`` / ``multiplication`` / ``large_numbers``: no
  faults; pure throughput / scaling.
- ``noisy_operator``: a predetermined slip (bit flip for register)
  after some operations; only the suanpan position check can catch any.
- ``audit``: slips as above, plus a checkpoint audit every few
  operations. Visible policies let an auditor re-read the beads against
  the recomputed checkpoint subtotal; a mismatch is detected and that
  segment is redone from the last good checkpoint. The register has no
  visible intermediate state to audit, so its errors run to the end.

Metrics per ``simulate`` call: ``completed`` tasks, ``correct`` tasks
(final value equals the Python-int expected value), ``detected_errors``
and ``undetected_errors`` (fault events caught / not caught; an
undetected fault whose effect later cancels still counts undetected),
``mean_ops`` (bead moves, or native register ops -- different units,
compared as native-operation counts), ``mean_ticks`` (bead moves +
carry pauses + check/audit scans, or register ticks), and
``error_rate`` = fraction of completed tasks with a wrong final value.
"""

from __future__ import annotations

import random

from .core import Abacus

POLICIES = ("soroban", "suanpan", "register")
SCENARIOS = (
    "addition_chain",
    "multiplication",
    "noisy_operator",
    "audit",
    "large_numbers",
)

_RODS = 12
_TASKS = 24
_AUDIT_EVERY = 4


# -- workload generation (policy-independent) ------------------------------


def _slip_schedule(rng: random.Random, n_ops: int, probability: float):
    """Predetermined fault per operation index, or None."""
    schedule = []
    for _ in range(n_ops):
        if rng.random() < probability:
            schedule.append(
                {
                    "rod_from_right": rng.randrange(0, 6),
                    "bead": rng.choice(("earth", "earth", "heaven")),
                    "direction": rng.choice((1, -1)),
                    "bit": rng.randrange(0, 21),
                }
            )
        else:
            schedule.append(None)
    return schedule


def _workload(scenario: str, seed: int) -> list[dict]:
    """Tasks: initial value, ops [(kind, operand)], expected, faults."""
    rng = random.Random(f"abacus:{seed}:{scenario}")
    tasks = []
    for _ in range(_TASKS):
        if scenario == "addition_chain":
            initial = rng.randrange(0, 10_000)
            ops = [("add", rng.randrange(1, 10_000)) for _ in range(8)]
            faults = _slip_schedule(rng, len(ops), 0.0)
        elif scenario == "multiplication":
            initial = rng.randrange(100, 1_000)
            ops = [("multiply", rng.randrange(11, 100))]
            faults = _slip_schedule(rng, len(ops), 0.0)
        elif scenario == "noisy_operator":
            initial = rng.randrange(0, 10_000)
            ops = [("add", rng.randrange(1, 10_000)) for _ in range(8)]
            faults = _slip_schedule(rng, len(ops), 0.30)
        elif scenario == "audit":
            initial = rng.randrange(0, 10_000)
            ops = [("add", rng.randrange(1, 10_000)) for _ in range(12)]
            faults = _slip_schedule(rng, len(ops), 0.18)
        elif scenario == "large_numbers":
            if rng.random() < 0.5:
                initial = rng.randrange(10**8, 10**9)
                ops = [("add", rng.randrange(10**8, 10**9)) for _ in range(6)]
            else:
                initial = rng.randrange(10**5, 10**6)
                ops = [("multiply", rng.randrange(1_000, 10_000))]
            faults = _slip_schedule(rng, len(ops), 0.0)
        else:  # pragma: no cover - guarded by simulate()
            raise ValueError(f"unknown scenario {scenario!r}")
        expected = initial
        for kind, operand in ops:
            expected = expected + operand if kind == "add" else expected * operand
        tasks.append(
            {
                "initial": initial,
                "ops": ops,
                "expected": expected,
                "faults": faults,
            }
        )
    return tasks


# -- policy execution --------------------------------------------------------


def _apply_abacus_op(abacus: Abacus, kind: str, operand: int) -> dict:
    return abacus.add(operand) if kind == "add" else abacus.multiply(operand)


def _inject_slip(abacus: Abacus, fault: dict) -> None:
    """Apply the predetermined slip; flip direction if physically blocked.

    A bead at the end of its travel cannot slip further that way, so the
    slip goes the other way. This is where the styles diverge: a
    suanpan earth bead can slip 4 -> 5 into a non-canonical state,
    while a soroban rod has no fifth earth bead, so the same event
    flips to 4 -> 3, an ordinary valid digit.
    """
    index = abacus.rods - 1 - fault["rod_from_right"]
    try:
        abacus.slip(index, fault["bead"], fault["direction"])
    except ValueError:
        abacus.slip(index, fault["bead"], -fault["direction"])


def _run_abacus(policy: str, scenario: str, task: dict) -> dict:
    abacus = Abacus(rods=_RODS, style=policy)
    trace = abacus.set_value(task["initial"])
    ops = ticks = trace["moves"]
    detected = undetected = 0

    # Audit bookkeeping: last verified checkpoint (snapshot + value) and
    # the segment of ops since, so a failed audit can redo just that
    # segment from the checkpoint state.
    checkpoint_snapshot = abacus.snapshot()
    checkpoint_value = task["initial"]
    segment: list[tuple[str, int]] = []
    segment_faults = 0  # faults in segment not already detected

    for i, ((kind, operand), fault) in enumerate(
        zip(task["ops"], task["faults"])
    ):
        snapshot = abacus.snapshot()
        trace = _apply_abacus_op(abacus, kind, operand)
        ops += trace["moves"]
        ticks += trace["moves"] + trace["carries"]
        segment.append((kind, operand))

        fault_caught = False
        if fault is not None:
            _inject_slip(abacus, fault)
            if policy == "suanpan":
                # Position check over the rods this operation touched.
                ticks += len(str(operand)) + 1
                if abacus.check():
                    # Anomaly seen: restore and redo the operation.
                    # Correction costs real bead moves.
                    detected += 1
                    fault_caught = True
                    restore_moves = abacus.restore(snapshot)
                    redo = _apply_abacus_op(abacus, kind, operand)
                    ops += restore_moves + redo["moves"]
                    ticks += restore_moves + redo["moves"] + redo["carries"]
            # soroban: no redundant form, check() would find nothing.
        elif policy == "suanpan":
            ticks += len(str(operand)) + 1  # check runs every operation

        if fault is not None and not fault_caught:
            segment_faults += 1

        is_checkpoint = scenario == "audit" and (
            (i + 1) % _AUDIT_EVERY == 0 or i == len(task["ops"]) - 1
        )
        if is_checkpoint:
            ticks += abacus.rods  # auditor scans every rod
            expected_here = checkpoint_value
            for seg_kind, seg_operand in segment:
                expected_here = (
                    expected_here + seg_operand
                    if seg_kind == "add"
                    else expected_here * seg_operand
                )
            if abacus.value() != expected_here:
                # Visible state disagrees with the recomputed subtotal:
                # detected, redo the segment from the last good state.
                detected += segment_faults
                restore_moves = abacus.restore(checkpoint_snapshot)
                ops += restore_moves
                ticks += restore_moves
                for seg_kind, seg_operand in segment:
                    redo = _apply_abacus_op(abacus, seg_kind, seg_operand)
                    ops += redo["moves"]
                    ticks += redo["moves"] + redo["carries"]
            else:
                undetected += segment_faults  # slipped but cancelled out
            checkpoint_snapshot = abacus.snapshot()
            checkpoint_value = abacus.value()
            segment = []
            segment_faults = 0

    undetected += segment_faults
    return {
        "final": abacus.value(),
        "ops": ops,
        "ticks": ticks,
        "detected": detected,
        "undetected": undetected,
    }


def _words(value: int) -> int:
    return max(1, (abs(value).bit_length() + 31) // 32)


def _run_register(scenario: str, task: dict) -> dict:
    value = task["initial"]
    ops = ticks = 1  # load
    undetected = 0
    for (kind, operand), fault in zip(task["ops"], task["faults"]):
        if kind == "add":
            cost = max(_words(value), _words(operand))
            value += operand
            ops += cost
            ticks += cost
        else:
            pairs = _words(value) * _words(operand)
            value *= operand
            ops += pairs
            ticks += 3 * pairs  # multiplier latency
        if fault is not None:
            value ^= 1 << fault["bit"]  # bit flip, invisible, unchecked
            undetected += 1
    # No position check, no visible intermediate state to audit.
    return {
        "final": value,
        "ops": ops,
        "ticks": ticks,
        "detected": 0,
        "undetected": undetected,
    }


# -- public API ----------------------------------------------------------------


def simulate(policy: str, scenario: str, seed: int = 42) -> dict:
    """Run one policy on one scenario's seeded workload; return metrics."""
    if policy not in POLICIES:
        raise ValueError(f"policy must be one of {POLICIES}, got {policy!r}")
    if scenario not in SCENARIOS:
        raise ValueError(f"scenario must be one of {SCENARIOS}, got {scenario!r}")
    tasks = _workload(scenario, seed)
    completed = correct = detected = undetected = 0
    total_ops = total_ticks = 0
    for task in tasks:
        if policy == "register":
            result = _run_register(scenario, task)
        else:
            result = _run_abacus(policy, scenario, task)
        completed += 1
        correct += result["final"] == task["expected"]
        detected += result["detected"]
        undetected += result["undetected"]
        total_ops += result["ops"]
        total_ticks += result["ticks"]
    return {
        "policy": policy,
        "scenario": scenario,
        "seed": seed,
        "completed": completed,
        "correct": correct,
        "undetected_errors": undetected,
        "detected_errors": detected,
        "mean_ops": total_ops / completed,
        "mean_ticks": total_ticks / completed,
        "error_rate": (completed - correct) / completed,
    }


def run_benchmark(seeds=(42, 43, 44, 45, 46)) -> dict:
    """Mean metrics per policy x scenario over ``seeds``.

    Returns ``{"policies": [...], "scenarios": [...], "results":
    {policy: {scenario: {metric: mean}}}}``. Counts (completed,
    correct, detected/undetected errors) are per-seed means too.
    """
    seeds = tuple(seeds)
    if not seeds:
        raise ValueError("seeds must be non-empty")
    metric_keys = (
        "completed",
        "correct",
        "undetected_errors",
        "detected_errors",
        "mean_ops",
        "mean_ticks",
        "error_rate",
    )
    results: dict[str, dict[str, dict[str, float]]] = {}
    for policy in POLICIES:
        results[policy] = {}
        for scenario in SCENARIOS:
            runs = [simulate(policy, scenario, seed) for seed in seeds]
            results[policy][scenario] = {
                key: sum(run[key] for run in runs) / len(runs)
                for key in metric_keys
            }
    return {
        "policies": list(POLICIES),
        "scenarios": list(SCENARIOS),
        "seeds": list(seeds),
        "results": results,
    }
