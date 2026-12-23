#!/usr/bin/env python3
"""Benchmark for Periscope Protocol (research toy, simulation only).

Runs every policy x scenario on identical seeded demand via the core
package's run_simulation(policy, scenario, seed=...) and writes
bench/results.json with per-seed raw metrics plus means.

Refusal rule (SPEC.md section 6): if the core simulation package is
absent, exit 2 and write nothing. Never fabricate numbers.
"""
import importlib
import json
import os
import statistics
import sys
from datetime import datetime, timezone

POLICIES = ["periscope", "periscope_peek", "direct", "fixed_mirror"]
SCENARIOS = ["open", "obstructed", "watchful", "busy", "sparse", "glint"]
SEEDS = [1, 2, 3, 4, 5, 6, 7, 8]

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS_PATH = os.path.join(REPO_ROOT, "bench", "results.json")

# Canonical metric -> aliases the core might use.
ALIASES = {
    "coverage": ["coverage", "coverage_fraction", "observed_fraction"],
    "detection_latency": ["detection_latency", "mean_detection_latency",
                          "latency", "mean_latency"],
    "exposure_ticks": ["exposure_ticks", "exposure", "exposed_ticks",
                       "ticks_exposed"],
    "spotted": ["spotted", "spotted_count", "detections", "times_spotted"],
    "staleness": ["staleness", "mean_staleness", "freshness", "mean_age",
                  "stale_ticks"],
    "sweeps": ["sweeps", "sweep_count", "num_sweeps", "peeks", "peek_count"],
}


class CoreAbsent(Exception):
    pass


def load_core():
    """Return run_simulation callable or raise CoreAbsent."""
    if REPO_ROOT not in sys.path:
        sys.path.insert(0, REPO_ROOT)
    for mod_name in ("periscope", "periscope.core", "periscope.sim",
                     "periscope.simulation"):
        try:
            mod = importlib.import_module(mod_name)
        except ImportError:
            continue
        fn = getattr(mod, "run_simulation", None)
        if callable(fn):
            return fn
    raise CoreAbsent(
        "core simulation package 'periscope' with run_simulation() not "
        "found; refusing to fabricate benchmark results")


def normalize(raw):
    """Map a core result dict onto canonical metric names, keeping extras."""
    if not isinstance(raw, dict):
        raise TypeError("run_simulation must return a dict, got %r" % type(raw))
    out = {}
    for canon, names in ALIASES.items():
        for name in names:
            if name in raw and isinstance(raw[name], (int, float)):
                out[canon] = raw[name]
                break
    # Preserve any other numeric metrics the core reports.
    for key, value in raw.items():
        if key not in out and isinstance(value, (int, float)):
            out[key] = value
    return out


def run_one(run_simulation, policy, scenario, seed):
    try:
        raw = run_simulation(policy, scenario, seed=seed)
    except TypeError:
        raw = run_simulation(policy, scenario, seed)
    return normalize(raw)


def run_matrix(run_simulation, policies=POLICIES, scenarios=SCENARIOS,
               seeds=SEEDS):
    results = {}
    for scenario in scenarios:
        results[scenario] = {}
        for policy in policies:
            per_seed = []
            for seed in seeds:
                metrics = run_one(run_simulation, policy, scenario, seed)
                per_seed.append({"seed": seed, "metrics": metrics})
            keys = sorted({k for row in per_seed for k in row["metrics"]})
            mean = {}
            for key in keys:
                vals = [r["metrics"][key] for r in per_seed
                        if key in r["metrics"]]
                if vals:
                    mean[key] = statistics.fmean(vals)
            results[scenario][policy] = {"per_seed": per_seed, "mean": mean}
    return results


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv:
        print("usage: bench.py [--help]", file=sys.stderr)
        return 1
    try:
        run_simulation = load_core()
    except CoreAbsent as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    try:
        results = run_matrix(run_simulation)
    except Exception as exc:  # core present but broken: honest failure
        print("error: benchmark run failed: %r" % (exc,), file=sys.stderr)
        return 1
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "note": "Research toy simulation; identical seeded demand per "
                "(scenario, seed) across policies. Honest losses included.",
        "policies": POLICIES,
        "scenarios": SCENARIOS,
        "seeds": SEEDS,
        "results": results,
    }
    os.makedirs(os.path.dirname(RESULTS_PATH), exist_ok=True)
    with open(RESULTS_PATH, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, sort_keys=True)
        fh.write("\n")
    for scenario in SCENARIOS:
        for policy in POLICIES:
            mean = results[scenario][policy]["mean"]
            print("%-11s %-15s coverage=%s spotted=%s exposure=%s" % (
                scenario, policy,
                ("%.3f" % mean["coverage"]) if "coverage" in mean else "n/a",
                ("%.2f" % mean["spotted"]) if "spotted" in mean else "n/a",
                ("%.1f" % mean["exposure_ticks"])
                if "exposure_ticks" in mean else "n/a"))
    print("wrote %s" % RESULTS_PATH)
    return 0


if __name__ == "__main__":
    sys.exit(main())
