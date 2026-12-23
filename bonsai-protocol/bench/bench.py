#!/usr/bin/env python3
"""Benchmark for the Bonsai Protocol simulation.

Runs every policy x every scenario x several seeds through the simulation
core (Slice A) and writes per-scenario/policy means of the headline metrics
to ``bench/results.json``.

This is a simulation benchmark: the numbers measure the mechanism inside
the model, not real trees and not real systems.

If the core is absent this script refuses: it exits 2 with a clear message
and writes nothing. It never fabricates results.

Seam for tests: setting ``BONSAI_FORCE_NO_CORE=1`` makes the core loader
behave as if no core were installed, so refusal paths can be exercised
even after the core lands. ``run_bench`` also accepts an injected core
object (anything exposing POLICIES, SCENARIOS and run_simulation).

Runnable as ``python3 bench/bench.py`` from the repository root (or from
anywhere; paths are resolved relative to this file).
"""

import importlib
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
RESULTS_PATH = ROOT / "bench" / "results.json"

# At least five seeds, fixed so runs are comparable across commits.
SEEDS = (11, 22, 33, 44, 55)

HEADLINE_METRICS = (
    "final_size",
    "peak_size",
    "mean_size",
    "final_health",
    "min_health",
    "delivered_value",
    "rejected_value",
    "pruned_value",
    "maintenance_cost",
    "pruning_cost",
    "repot_count",
    "rewrite_count",
    "incidents",
    "total_cost",
    "cost_per_value",
    "value_per_size",
)

LABEL = (
    "Simulation benchmark: numbers measure the mechanism inside the model, "
    "not real trees or real systems."
)


def load_core():
    """Return the simulation core module, or None if it is absent.

    The contract API (POLICIES, SCENARIOS, run_simulation) may live in
    ``bonsai.core``, ``bonsai.sim`` or the ``bonsai`` package itself;
    try each defensively. ``BONSAI_FORCE_NO_CORE=1`` forces absence.
    """
    if os.environ.get("BONSAI_FORCE_NO_CORE") == "1":
        return None
    # Append (not prepend) the repo root so an explicitly provided
    # PYTHONPATH entry wins; the in-repo package is still found.
    if str(ROOT) not in sys.path:
        sys.path.append(str(ROOT))
    for name in ("bonsai.core", "bonsai.sim", "bonsai"):
        try:
            module = importlib.import_module(name)
        except ImportError:
            continue
        if all(hasattr(module, attr)
               for attr in ("POLICIES", "SCENARIOS", "run_simulation")):
            return module
    return None


def scenario_names(core):
    scenarios = core.SCENARIOS
    if isinstance(scenarios, dict):
        return sorted(scenarios)
    return sorted(scenarios)


def run_bench(core, seeds=SEEDS, out_path=RESULTS_PATH):
    """Run the full grid through ``core`` and write means to ``out_path``.

    Returns the results dict that was written. Raises whatever the core
    raises; writes nothing until every run has completed, so a failed
    benchmark never leaves a partial or fabricated results file.
    """
    policies = list(core.POLICIES)
    scenarios = scenario_names(core)
    results = {}
    for scenario in scenarios:
        results[scenario] = {}
        for policy in policies:
            totals = {metric: 0.0 for metric in HEADLINE_METRICS}
            for seed in seeds:
                run = core.run_simulation(policy, scenario, seed=seed)
                for metric in HEADLINE_METRICS:
                    totals[metric] += float(run[metric])
            means = {metric: round(totals[metric] / len(seeds), 6)
                     for metric in HEADLINE_METRICS}
            means["runs"] = len(seeds)
            results[scenario][policy] = means
    payload = {
        "simulation": True,
        "label": LABEL,
        "seeds": list(seeds),
        "policies": policies,
        "scenarios": scenarios,
        "metrics": list(HEADLINE_METRICS),
        "results": results,
    }
    out_path = pathlib.Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2) + "\n")
    return payload


def print_summary(payload):
    print(LABEL)
    print("seeds: %s" % ", ".join(str(s) for s in payload["seeds"]))
    for scenario in payload["scenarios"]:
        print("\n%s" % scenario)
        for policy in payload["policies"]:
            m = payload["results"][scenario][policy]
            print(
                "  %-10s final_size=%8.2f health=%.3f value=%9.2f "
                "total_cost=%9.2f cost/value=%.3f incidents=%.2f"
                % (policy, m["final_size"], m["final_health"],
                   m["delivered_value"], m["total_cost"],
                   m["cost_per_value"], m["incidents"])
            )


def main(argv=None, core=None, out_path=RESULTS_PATH):
    """Exit 0 on success, 2 on refusal (no core) or usage, 1 on error."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv:
        print("usage: python3 bench/bench.py   (no arguments)",
              file=sys.stderr)
        return 2
    if core is None:
        core = load_core()
    if core is None:
        print(
            "error: simulation core not found (expected bonsai.core or "
            "bonsai.sim exposing POLICIES, SCENARIOS, run_simulation). "
            "Refusing to benchmark: no results written, nothing fabricated.",
            file=sys.stderr,
        )
        return 2
    try:
        payload = run_bench(core, out_path=out_path)
    except Exception as exc:  # core error: report, write nothing new
        print("error: benchmark failed: %s" % exc, file=sys.stderr)
        return 1
    print_summary(payload)
    print("\nwrote %s" % out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
