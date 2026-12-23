#!/usr/bin/env python3
"""Run the Abacus Protocol benchmark and write bench/results.json.

Imports run_benchmark from the core (abacus.sim, Slice A). If the core is
absent this refuses with exit code 2 rather than fabricating, estimating,
or reusing stale numbers (SPEC.md section 8.3).

Exit codes: 0 success, 2 core absent (refusal), 1 other error.
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RESULTS = ROOT / "bench" / "results.json"


def _core_absent(exc):
    name = getattr(exc, "name", None) or ""
    return name == "abacus" or name.startswith("abacus.")


def main(argv=None):
    try:
        from abacus.sim import run_benchmark
    except ModuleNotFoundError as exc:
        if _core_absent(exc):
            print(
                "refusing to benchmark: core package 'abacus' is absent "
                f"({exc}). No results written; numbers are never "
                "fabricated. Land Slice A (abacus/sim.py) first.",
                file=sys.stderr,
            )
            return 2
        print(f"error: benchmark dependency missing: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # core present but broken
        print(f"error: could not import abacus.sim: {exc}", file=sys.stderr)
        return 1

    try:
        results = run_benchmark()
    except Exception as exc:
        print(f"error: run_benchmark failed: {exc}", file=sys.stderr)
        return 1

    if not isinstance(results, dict) or not {"policies", "scenarios",
                                              "results"} <= set(results):
        print("error: run_benchmark returned an unexpected shape; "
              "expected dict with policies/scenarios/results",
              file=sys.stderr)
        return 1

    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    RESULTS.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n")

    print(f"wrote {RESULTS}")
    print(f"policies:  {', '.join(map(str, results['policies']))}")
    print(f"scenarios: {', '.join(map(str, results['scenarios']))}")
    for policy in results["policies"]:
        for scenario in results["scenarios"]:
            metrics = results["results"].get(policy, {}).get(scenario, {})
            if metrics:
                summary = " ".join(
                    f"{k}={v:.3g}" if isinstance(v, float) else f"{k}={v}"
                    for k, v in sorted(metrics.items()))
                print(f"{policy:>9} {scenario:<16} {summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
