#!/usr/bin/env python3
"""Benchmark: managed vs static codebase ecosystem, over several seeds.

Imports the real core (``ecosystem.simulate``) when it is present. Only if
the core is absent (parallel slice development) does it fall back to a
small deterministic stub that mimics the metrics interface; in that case
``results.json`` records ``"engine": "stub"`` and the numbers are plumbing
placeholders, not findings. Integration regenerates results against the
real core. See SPEC.md section 10.

Deterministic: same code and seeds produce a byte-identical results file.
Import-safe: importing this module runs nothing.
"""

import json
import math
import os
import random
import sys

# Make the repo root importable when run as `python bench/benchmark.py`
# (in that case sys.path[0] is bench/, not the repo root).
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

try:
    from ecosystem import simulate as _real_simulate

    ENGINE = "real"
except ImportError:  # core absent during parallel development only
    _real_simulate = None
    ENGINE = "stub"

DEFAULT_SEEDS = (42, 7, 123, 2024, 31337)
DEFAULT_GENERATIONS = 60
DEFAULT_N = 60
FINAL_KEYS = ("dead_fraction", "change_cost", "diversity", "population")
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results.json")


def _stub_simulate(managed=True, generations=60, seed=42, n=60):
    """Deterministic placeholder with the core's metrics interface.

    NOT the real model: simple closed-form drift (managed dead fraction
    decays, static accumulates) plus seeded noise, so the benchmark, CLI
    and tests can be built before Slice A lands. Results produced with
    this are marked "engine": "stub" and must never be quoted as findings.
    """
    rng = random.Random(seed * 2 + (1 if managed else 0))
    dead0 = 0.20 + rng.random() * 0.10
    diversity0 = 1.6 + rng.random() * 0.4
    size0 = n * (180.0 + rng.random() * 80.0)
    history = []
    for gen in range(generations + 1):
        t = gen / max(generations, 1)
        noise = (rng.random() - 0.5) * 0.01
        if managed:
            dead = max(0.02, dead0 * math.exp(-2.2 * t) + noise)
            population = int(round(n * (1.0 + 0.25 * (1.0 - math.exp(-2.0 * t)))))
            diversity = diversity0 + 0.35 * t + noise
            total_size = size0 * (1.0 - 0.18 * t + 0.10 * t * t)
            mean_fitness = 0.30 + 0.25 * t
        else:
            dead = min(0.65, dead0 + 0.30 * t + noise)
            population = n
            diversity = max(0.4, diversity0 - 0.45 * t + noise)
            total_size = size0 * (1.0 + 0.45 * t)
            mean_fitness = max(0.05, 0.30 - 0.16 * t)
        change_cost = total_size * (1.0 + dead) / max(diversity, 0.1)
        history.append({
            "generation": gen,
            "population": population,
            "dead_fraction": round(dead, 6),
            "diversity": round(diversity, 6),
            "total_size": round(total_size, 6),
            "mean_fitness": round(mean_fitness, 6),
            "change_cost": round(change_cost, 6),
        })
    return history


def simulate(managed=True, generations=60, seed=42, n=60):
    """Run one ecosystem via the real core if present, else the stub."""
    fn = _real_simulate if _real_simulate is not None else _stub_simulate
    return fn(managed=managed, generations=generations, seed=seed, n=n)


def summarise(history):
    """Extract the final-generation headline metrics from a history."""
    if not history:
        raise ValueError("empty simulation history")
    final = history[-1]
    missing = [k for k in FINAL_KEYS if k not in final]
    if missing:
        raise KeyError("final metrics missing keys: %s" % ", ".join(missing))
    return {
        "dead_fraction": round(float(final["dead_fraction"]), 6),
        "change_cost": round(float(final["change_cost"]), 6),
        "diversity": round(float(final["diversity"]), 6),
        "population": int(final["population"]),
    }


def _mean_final(per_seed):
    count = len(per_seed)
    return {
        "dead_fraction": round(
            sum(r["final"]["dead_fraction"] for r in per_seed) / count, 6),
        "change_cost": round(
            sum(r["final"]["change_cost"] for r in per_seed) / count, 6),
        "diversity": round(
            sum(r["final"]["diversity"] for r in per_seed) / count, 6),
        "population": round(
            sum(r["final"]["population"] for r in per_seed) / count, 6),
    }


def run_benchmark(seeds=DEFAULT_SEEDS, generations=DEFAULT_GENERATIONS,
                  n=DEFAULT_N):
    """Run managed vs static over ``seeds``; return the results dict."""
    seeds = tuple(seeds)
    if not seeds:
        raise ValueError("at least one seed is required")
    results = {
        "engine": ENGINE,
        "generations": generations,
        "n": n,
        "seeds": list(seeds),
    }
    for label, managed in (("managed", True), ("static", False)):
        per_seed = []
        for seed in seeds:
            history = simulate(managed=managed, generations=generations,
                               seed=seed, n=n)
            per_seed.append({"seed": seed, "final": summarise(history)})
        results[label] = {
            "per_seed": per_seed,
            "mean_final": _mean_final(per_seed),
        }
    return results


def write_results(results, path=RESULTS_PATH):
    """Write results as deterministic JSON (sorted keys, trailing newline)."""
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return path


def format_table(results):
    """Render the mean-final comparison as a plain-text table."""
    lines = [
        "Codebase Ecosystem benchmark (engine: %s, generations: %d, n: %d, "
        "seeds: %s)" % (results["engine"], results["generations"],
                        results["n"],
                        ", ".join(str(s) for s in results["seeds"])),
        "%-10s %14s %14s %12s %12s" % ("regime", "dead_fraction",
                                       "change_cost", "diversity",
                                       "population"),
    ]
    for label in ("managed", "static"):
        mean = results[label]["mean_final"]
        lines.append("%-10s %14.4f %14.2f %12.4f %12.2f" % (
            label, mean["dead_fraction"], mean["change_cost"],
            mean["diversity"], mean["population"]))
    if results["engine"] == "stub":
        lines.append("NOTE: stub engine (core absent) - placeholder numbers, "
                     "not findings. See SPEC.md section 10.")
    return "\n".join(lines)


def main(argv=None, output_path=RESULTS_PATH):
    """Run the benchmark, write results.json, print the table. Returns 0."""
    if argv:
        raise ValueError("benchmark takes no arguments: %r" % (argv,))
    results = run_benchmark()
    write_results(results, output_path)
    print(format_table(results))
    print("wrote %s" % output_path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
