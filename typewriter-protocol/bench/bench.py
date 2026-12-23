#!/usr/bin/env python3
"""Benchmark for the Typewriter Protocol simulation.

Runs every layout (policy) x every scenario x every declared seed through
the simulation core (`typewriter` package, Slice A) and writes the full
grid to bench/results.json. See SPEC.md Sections 6-7 for the measurement
rules: identical seeded traces across layouts, every cell reported, no
cherry-picking.

Honesty rule: if the simulation core is absent, this script refuses with
exit code 2 and writes nothing. It never fabricates, estimates, or replays
results. Exit codes: 0 success, 2 refusal/usage, 1 runtime error.
"""

import argparse
import importlib
import json
import sys
from pathlib import Path

# Binding lists from CONTRACT.md. The benchmark covers all of them.
POLICIES = ["qwerty", "dvorak", "colemak", "alphabetical"]
SCENARIOS = ["slow", "office", "fast", "burst", "long_document", "worn_ribbon"]
DEFAULT_SEEDS = [1, 7, 42]

# Places the core's run_simulation may live, in preference order. The
# contract fixes the function signature, not the module layout.
_CORE_MODULES = [
    "typewriter",
    "typewriter.core",
    "typewriter.simulation",
    "typewriter.sim",
    "typewriter.engine",
    "typewriter.model",
]


class CoreAbsent(Exception):
    """The typewriter core package is not present: refuse, don't fabricate."""


def repo_root():
    """Repository root = parent of the bench/ directory holding this file."""
    return Path(__file__).resolve().parent.parent


def load_core(root=None):
    """Return the core's run_simulation callable.

    Raises CoreAbsent if the `typewriter` package is not present at all,
    and RuntimeError if it is present but broken or lacks the API.
    """
    root = Path(root) if root is not None else repo_root()
    if not (root / "typewriter").exists():
        raise CoreAbsent(
            "simulation core not found: no 'typewriter' package under "
            f"{root} (Slice A). Refusing to fabricate benchmark results."
        )
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    for name in _CORE_MODULES:
        try:
            module = importlib.import_module(name)
        except ModuleNotFoundError as exc:
            # A missing submodule candidate is fine; a missing dependency
            # inside an existing module is a real error.
            if exc.name == name or (exc.name or "").startswith(name + "."):
                continue
            raise RuntimeError(f"core module {name} failed to import: {exc}") from exc
        except Exception as exc:  # core present but broken
            raise RuntimeError(f"core module {name} failed to import: {exc}") from exc
        run = getattr(module, "run_simulation", None)
        if callable(run):
            return run
    raise RuntimeError(
        "typewriter package present but no run_simulation(policy, scenario, "
        "seed=42) found in: " + ", ".join(_CORE_MODULES)
    )


def run_bench(run_simulation, seeds):
    """Run the full policies x scenarios x seeds grid; return result dicts."""
    results = []
    for policy in POLICIES:
        for scenario in SCENARIOS:
            for seed in seeds:
                result = run_simulation(policy, scenario, seed=seed)
                if not isinstance(result, dict):
                    raise RuntimeError(
                        f"run_simulation({policy!r}, {scenario!r}, seed={seed}) "
                        f"returned {type(result).__name__}, expected dict"
                    )
                # Record the cell identity from the grid itself so a core
                # that omits these fields cannot blur which cell this is.
                result = dict(result)
                result.setdefault("policy", policy)
                result.setdefault("scenario", scenario)
                result.setdefault("seed", seed)
                results.append(result)
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Run all layouts x scenarios x seeds; write bench/results.json. "
        "Refuses (exit 2) without the simulation core; never fabricates."
    )
    parser.add_argument(
        "--seeds",
        default=",".join(str(s) for s in DEFAULT_SEEDS),
        help="comma-separated seeds (default: %(default)s)",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="output path (default: bench/results.json in the repo)",
    )
    args = parser.parse_args(argv)

    try:
        seeds = [int(part) for part in args.seeds.split(",") if part.strip()]
    except ValueError:
        parser.error("--seeds must be comma-separated integers")  # exits 2
    if not seeds:
        parser.error("--seeds must name at least one seed")  # exits 2

    try:
        run_simulation = load_core()
    except CoreAbsent as exc:
        print(f"bench: {exc}", file=sys.stderr)
        return 2
    except RuntimeError as exc:
        print(f"bench: {exc}", file=sys.stderr)
        return 1

    try:
        results = run_bench(run_simulation, seeds)
    except Exception as exc:
        print(f"bench: simulation failed: {exc}", file=sys.stderr)
        return 1

    output = Path(args.output) if args.output else repo_root() / "bench" / "results.json"
    payload = {
        "generated_by": "bench/bench.py",
        "note": "Simulation model outputs, not measurements of real machines "
        "or typists. See SPEC.md Sections 7 and 9.",
        "policies": POLICIES,
        "scenarios": SCENARIOS,
        "seeds": seeds,
        "results": results,
    }
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    except OSError as exc:
        print(f"bench: could not write {output}: {exc}", file=sys.stderr)
        return 1

    print(
        f"bench: {len(results)} runs "
        f"({len(POLICIES)} layouts x {len(SCENARIOS)} scenarios x "
        f"{len(seeds)} seeds) -> {output}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
