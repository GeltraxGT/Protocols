#!/usr/bin/env python3
"""Darkroom Protocol benchmark.

RESEARCH TOY -- simulation only. Not secure messaging.

Runs every policy x scenario combination through the core simulation
(Slice A: ``darkroom.run_simulation(policy, scenario, seed=...)``) and
writes the returned metric dicts verbatim to ``bench/results.json``.

Without the core this refuses to run (exit 2) and writes nothing:
benchmark numbers are never invented, estimated, or backfilled.
Exit codes: 0 success, 2 core absent (refusal), 1 runtime failure.
"""
import json
import os
import sys
from pathlib import Path

POLICIES = ("darkroom", "darkroom_no_postage", "directory")
SCENARIOS = (
    "calm",
    "fast_rotation",
    "clock_skew",
    "sybil_flood",
    "observer_watch",
    "predictor",
)
SEEDS = (1, 2, 3)

ROOT = Path(__file__).resolve().parent.parent
RESULTS_PATH = Path(__file__).resolve().parent / "results.json"


class CoreAbsent(Exception):
    """The Slice A core simulation is not present in this checkout."""


def load_core(root=ROOT):
    """Import ``darkroom`` from *root* and return its run_simulation.

    Raises CoreAbsent if the package (or the function) is missing, so
    callers can refuse cleanly instead of fabricating numbers. Other
    import errors mean a present-but-broken core and propagate.
    """
    root = str(root)
    if root not in sys.path:
        sys.path.insert(0, root)
    try:
        import darkroom
    except ModuleNotFoundError as exc:
        # Only a missing darkroom package itself counts as "absent";
        # a missing import *inside* the core is a broken core.
        if exc.name == "darkroom":
            raise CoreAbsent(
                "core simulation absent: no 'darkroom' package in "
                f"{root} (Slice A not merged yet); refusing to "
                "fabricate results"
            ) from exc
        raise
    run_simulation = getattr(darkroom, "run_simulation", None)
    if not callable(run_simulation):
        raise CoreAbsent(
            "core simulation absent: 'darkroom' package has no callable "
            "run_simulation(policy, scenario, seed=...); refusing to "
            "fabricate results"
        )
    return run_simulation


def run_bench(run_simulation, seeds=SEEDS):
    """Run all policy x scenario x seed combinations.

    Returns a JSON-serialisable payload recording each metric dict
    exactly as the core returned it. Raises ValueError/TypeError if
    the core returns something that is not a JSON-serialisable dict.
    """
    results = []
    for policy in POLICIES:
        for scenario in SCENARIOS:
            for seed in seeds:
                metrics = run_simulation(policy, scenario, seed=seed)
                if not isinstance(metrics, dict):
                    raise TypeError(
                        f"run_simulation({policy!r}, {scenario!r}, "
                        f"seed={seed}) returned {type(metrics).__name__}, "
                        "expected a dict"
                    )
                # Raises TypeError if not JSON-serialisable.
                json.dumps(metrics)
                results.append(
                    {
                        "policy": policy,
                        "scenario": scenario,
                        "seed": seed,
                        "metrics": metrics,
                    }
                )
    return {
        "research_toy": True,
        "note": (
            "Simulation only -- not secure messaging. Metrics are the "
            "core's run_simulation() dicts recorded verbatim; identical "
            "seeded demand across policies per CONTRACT.md."
        ),
        "source": "darkroom.run_simulation(policy, scenario, seed=seed)",
        "policies": list(POLICIES),
        "scenarios": list(SCENARIOS),
        "seeds": list(seeds),
        "results": results,
    }


def write_results(payload, path=RESULTS_PATH):
    """Write *payload* to *path* atomically (temp file + rename)."""
    path = Path(path)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    os.replace(tmp, path)
    return path


def main(argv=None):
    try:
        run_simulation = load_core()
    except CoreAbsent as exc:
        print(f"bench: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # present but broken core
        print(f"bench: core failed to load: {exc!r}", file=sys.stderr)
        return 1
    try:
        payload = run_bench(run_simulation)
        path = write_results(payload)
    except Exception as exc:
        print(f"bench: benchmark failed: {exc!r}", file=sys.stderr)
        return 1
    print(
        f"bench: wrote {len(payload['results'])} runs "
        f"({len(POLICIES)} policies x {len(SCENARIOS)} scenarios x "
        f"{len(SEEDS)} seeds) to {path}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
