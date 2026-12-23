#!/usr/bin/env python3
"""Pollinator Protocol benchmark (simulation).

Runs the policy matrix from SPEC.md section 8 against the real core in
pollinator/sim.py: policies open/selective/strict plus the central
registry baseline, contaminant on and off, several seeds per cell.

If the core is absent this refuses with exit code 2 and writes nothing.
Results are never fabricated: bench/results.json only ever contains
output of actual Simulation runs.

Usage: python3 bench/benchmark.py [--seeds N] [--out PATH]
Exit codes: 0 success, 2 core absent, 1 usage error / run failure.
"""
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

DEFAULT_SEEDS = list(range(1, 11))  # 10 seeds; contract requires >= 5
DEFAULT_OUT = os.path.join(ROOT, "bench", "results.json")

# (config label, policy, registry). Registry runs under selective so the
# comparison isolates transport (bees vs registry), per SPEC section 7.
CONFIGS = [
    ("open", "open", False),
    ("selective", "selective", False),
    ("strict", "strict", False),
    ("registry", "selective", True),
]

REQUIRED_KEYS = {
    "policy", "registry", "seed", "ticks", "coverage", "time_to_90",
    "contamination_rate", "cross_pollinations", "rejections",
    "accepted", "mean_knowledge",
}

MEAN_KEYS = [
    "coverage", "contamination_rate", "cross_pollinations",
    "rejections", "accepted", "mean_knowledge",
]


class CoreAbsent(Exception):
    """pollinator/sim.py is not present (Slice A not merged yet)."""


def load_simulation():
    """Import Simulation from the core, or raise CoreAbsent."""
    try:
        from pollinator.sim import Simulation
    except ImportError as exc:
        raise CoreAbsent(
            "simulation core absent: pollinator/sim.py not importable "
            f"({exc}). Refusing to fabricate benchmark results."
        ) from exc
    return Simulation


def aggregate(runs):
    """Summarise raw run dicts for one matrix cell.

    time_to_90 is averaged only over runs that reached 90% coverage, and
    the reached fraction is reported alongside (SPEC section 8).
    """
    if not runs:
        raise ValueError("aggregate() needs at least one run")
    summary = {"n_runs": len(runs)}
    for key in MEAN_KEYS:
        summary[f"mean_{key}"] = statistics.fmean(r[key] for r in runs)
    reached = [r["time_to_90"] for r in runs if r["time_to_90"] is not None]
    summary["time_to_90_reached_fraction"] = len(reached) / len(runs)
    summary["mean_time_to_90"] = (
        statistics.fmean(reached) if reached else None
    )
    return summary


def run_benchmark(sim_cls, seeds=None):
    """Run the full matrix with sim_cls; return the results dict.

    Pure with respect to the filesystem: callers decide whether/where to
    write. Raises ValueError if a run returns a malformed result dict.
    """
    seeds = list(DEFAULT_SEEDS if seeds is None else seeds)
    if len(seeds) < 5:
        raise ValueError(f"benchmark requires >= 5 seeds, got {len(seeds)}")
    cells = []
    for label, policy, registry in CONFIGS:
        for contaminant in (False, True):
            runs = []
            for seed in seeds:
                result = sim_cls(
                    seed=seed, policy=policy,
                    contaminant=contaminant, registry=registry,
                ).run()
                missing = REQUIRED_KEYS - set(result)
                if missing:
                    raise ValueError(
                        f"Simulation.run() missing keys {sorted(missing)} "
                        f"(config={label}, contaminant={contaminant}, "
                        f"seed={seed})"
                    )
                runs.append(result)
            cells.append({
                "config": label,
                "policy": policy,
                "registry": registry,
                "contaminant": contaminant,
                "seeds": seeds,
                "runs": runs,
                "summary": aggregate(runs),
            })
    return {
        "simulation": True,
        "note": (
            "Simulation output from pollinator/sim.py via "
            "bench/benchmark.py. Not measurements of a real system. "
            "See SPEC.md sections 6, 8, 10 for honest limits."
        ),
        "parameters": {
            "seeds": seeds,
            "configs": [label for label, _, _ in CONFIGS],
            "contaminant": [False, True],
            "simulation_defaults": (
                "n_flowers=60, n_species=4, n_bees=12, ticks=200 "
                "(Simulation defaults; only seed/policy/contaminant/"
                "registry vary)"
            ),
        },
        "results": cells,
    }


def format_table(data):
    lines = [
        "Pollinator Protocol benchmark (simulation)",
        f"{'config':<10} {'contam':<7} {'coverage':>9} {'t90':>7} "
        f"{'reached':>8} {'contam%':>8} {'cross':>8} {'reject':>8}",
    ]
    for cell in data["results"]:
        s = cell["summary"]
        t90 = ("-" if s["mean_time_to_90"] is None
               else f"{s['mean_time_to_90']:.1f}")
        lines.append(
            f"{cell['config']:<10} "
            f"{'on' if cell['contaminant'] else 'off':<7} "
            f"{s['mean_coverage']:>9.3f} {t90:>7} "
            f"{s['time_to_90_reached_fraction']:>8.2f} "
            f"{s['mean_contamination_rate'] * 100:>7.1f}% "
            f"{s['mean_cross_pollinations']:>8.1f} "
            f"{s['mean_rejections']:>8.1f}"
        )
    return "\n".join(lines)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    seeds = None
    out = DEFAULT_OUT
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg in ("-h", "--help"):
            print(__doc__.strip())
            return 0
        elif arg == "--seeds" and i + 1 < len(argv):
            try:
                n = int(argv[i + 1])
            except ValueError:
                print(f"error: --seeds needs an integer, got {argv[i+1]!r}",
                      file=sys.stderr)
                return 1
            if n < 5:
                print("error: --seeds must be >= 5 (SPEC section 8)",
                      file=sys.stderr)
                return 1
            seeds = list(range(1, n + 1))
            i += 2
        elif arg == "--out" and i + 1 < len(argv):
            out = argv[i + 1]
            i += 2
        else:
            print(f"error: unknown argument {arg!r}\n"
                  "usage: benchmark.py [--seeds N] [--out PATH]",
                  file=sys.stderr)
            return 1

    try:
        sim_cls = load_simulation()
    except CoreAbsent as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    try:
        data = run_benchmark(sim_cls, seeds=seeds)
    except Exception as exc:  # core present but run failed: honest 1
        print(f"error: benchmark run failed: {exc}", file=sys.stderr)
        return 1

    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, sort_keys=True)
        fh.write("\n")
    print(format_table(data))
    print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
