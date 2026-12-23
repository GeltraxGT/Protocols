#!/usr/bin/env python3
"""Prism Protocol benchmark runner.

RESEARCH TOY — do not use in production.

Runs every policy x scenario from the prism core simulator, averaging
seeds 42..46, and writes bench/results.json. Also measures byte
overhead for message sizes 32 / 200 / 2000 using real split_message
output (share lengths), not estimates.

If the prism core cannot be imported, this script refuses: it prints
an error to stderr, exits 2, and writes NO results file. Fabricating
numbers without the core would be worse than having no numbers.

Exit codes: 0 success, 2 core missing/unimportable, 1 other failure.
"""
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

SEEDS = (42, 43, 44, 45, 46)
TRIALS = 400
OVERHEAD_SIZES = (32, 200, 2000)
# Policy shapes, per CONTRACT.md. Used only to label the overhead
# table; byte counts are measured from actual shares.
POLICY_SHAPES = {
    "prism": {"k": 3, "n": 5},
    "prism_wide": {"k": 5, "n": 9},
    "single_e2e": {"k": 1, "n": 1},
    "replicated": {"k": 1, "n": 5},
}
AVERAGED_KEYS = (
    "reconstruction_rate",
    "compromise_rate",
    "overhead_ratio",
    "mean_latency_ticks",
    "metadata_exposure",
)


def load_core():
    """Import the Slice A core. Returns module or raises ImportError."""
    import prism  # noqa: F401  (presence check with a clear failure)
    from prism import POLICIES, SCENARIOS, run_simulation, split_message

    return POLICIES, SCENARIOS, run_simulation, split_message


def run_bench():
    try:
        policies, scenarios, run_simulation, split_message = load_core()
    except Exception as exc:  # ImportError or a broken core
        print(
            "error: prism core is not importable (%s: %s). "
            "Refusing to write bench/results.json without the core; "
            "no numbers have been fabricated." % (type(exc).__name__, exc),
            file=sys.stderr,
        )
        return 2

    results = []
    for policy in policies:
        for scenario in scenarios:
            runs = [
                run_simulation(policy, scenario, trials=TRIALS, seed=seed)
                for seed in SEEDS
            ]
            entry = {
                "policy": policy,
                "scenario": scenario,
                "trials_per_seed": TRIALS,
                "seeds": list(SEEDS),
                "shares_sent": runs[0]["shares_sent"],
                "shares_needed": runs[0]["shares_needed"],
            }
            for key in AVERAGED_KEYS:
                entry[key] = statistics.fmean(run[key] for run in runs)
            results.append(entry)

    overhead = []
    for size in OVERHEAD_SIZES:
        message = b"x" * size
        for policy in policies:
            shape = POLICY_SHAPES[policy]
            shares = split_message(message, shape["k"], shape["n"])
            share_len = len(shares[0].data)
            if any(len(s.data) != share_len for s in shares):
                print(
                    "error: shares of unequal length for %s at %d bytes"
                    % (policy, size),
                    file=sys.stderr,
                )
                return 1
            bytes_sent = share_len * len(shares)
            overhead.append(
                {
                    "message_bytes": size,
                    "policy": policy,
                    "k": shape["k"],
                    "shares_sent": len(shares),
                    "share_bytes": share_len,
                    "bytes_sent": bytes_sent,
                    "overhead_ratio": bytes_sent / size,
                }
            )

    payload = {
        "research_toy": True,
        "note": (
            "RESEARCH TOY. Simulated policies/scenarios from the prism "
            "core; rates averaged over seeds 42..46, %d trials each. "
            "Overhead measured from real split_message share lengths."
            % TRIALS
        ),
        "seeds": list(SEEDS),
        "trials_per_seed": TRIALS,
        "policies": list(policies),
        "scenarios": list(scenarios),
        "results": results,
        "overhead": overhead,
    }

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
        fh.write("\n")

    print("Prism bench (RESEARCH TOY) — seeds %s, %d trials each"
          % (",".join(str(s) for s in SEEDS), TRIALS))
    print("%-12s %-18s %8s %10s %8s %8s %9s"
          % ("policy", "scenario", "recon", "compromise",
             "overhead", "latency", "metadata"))
    for entry in results:
        print("%-12s %-18s %8.3f %10.3f %8.2f %8.2f %9.3f"
              % (entry["policy"], entry["scenario"],
                 entry["reconstruction_rate"], entry["compromise_rate"],
                 entry["overhead_ratio"], entry["mean_latency_ticks"],
                 entry["metadata_exposure"]))
    print()
    print("Overhead by message size (measured share bytes):")
    print("%-14s %-12s %6s %10s %10s %8s"
          % ("message_bytes", "policy", "shares", "share_bytes",
             "bytes_sent", "ratio"))
    for row in overhead:
        print("%-14d %-12s %6d %10d %10d %8.2f"
              % (row["message_bytes"], row["policy"], row["shares_sent"],
                 row["share_bytes"], row["bytes_sent"],
                 row["overhead_ratio"]))
    print()
    print("wrote %s" % out_path)
    return 0


if __name__ == "__main__":
    sys.exit(run_bench())
