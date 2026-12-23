#!/usr/bin/env python3
"""Benchmark Mirage Protocol policies against plain E2E (Slice B).

RESEARCH TOY — NOT A SECURITY PRODUCT. Nothing here protects anyone.
This benchmark only compares policies inside the simulation model, on
identical seeded demand. It contains no instructions to evade law.

Exit codes: 0 success, 2 refusal (mirage core missing — numbers are
never fabricated), 1 usage/runtime error.

Usage: python3 bench/bench.py [--seed N] [--ticks N] [--out PATH]
Writes bench/results.json by default.
"""
import importlib
import json
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POLICIES = ("plain", "deniable", "deniable_mirage")
SCENARIOS = ("casual", "coercion", "forensic", "long_term", "metadata_rich")
EXPECTED_METRICS = (
    "overhead_ratio", "decoy_believability", "detection_probability",
    "metadata_leak", "maintenance_cost", "usability_cost",
    "real_delivered", "decoy_presented",
)
BANNER = "RESEARCH TOY — NOT A SECURITY PRODUCT. Nothing here protects anyone."
USAGE = "usage: bench.py [--seed N] [--ticks N] [--out PATH]"


class CoreMissing(Exception):
    """The mirage core is absent; refuse rather than fabricate numbers."""


def load_run_simulation(repo_root=REPO_ROOT):
    """Return mirage.run_simulation, or raise CoreMissing / RuntimeError.

    MIRAGE_FORCE_NO_CORE=1 forces the refusal path (used by tests so the
    refusal behaviour stays covered after Slice A lands the core).
    """
    if os.environ.get("MIRAGE_FORCE_NO_CORE") == "1":
        raise CoreMissing("mirage core forced absent (MIRAGE_FORCE_NO_CORE=1)")
    if not (os.path.isdir(os.path.join(repo_root, "mirage"))
            or os.path.isfile(os.path.join(repo_root, "mirage.py"))):
        raise CoreMissing(
            "mirage core not found (no mirage/ package in repo root); "
            "Slice A has not landed or this is not a full checkout")
    if repo_root not in sys.path:
        sys.path.insert(0, repo_root)
    try:
        package = importlib.import_module("mirage")
    except Exception as exc:  # core present but broken: honest error, exit 1
        raise RuntimeError(f"mirage core present but failed to import: {exc}") from exc
    if callable(getattr(package, "run_simulation", None)):
        return package.run_simulation
    for name in ("core", "simulation", "sim", "engine"):
        try:
            module = importlib.import_module(f"mirage.{name}")
        except Exception:
            continue
        if callable(getattr(module, "run_simulation", None)):
            return module.run_simulation
    raise CoreMissing(
        "mirage package present but run_simulation not found "
        "(checked mirage, mirage.core, mirage.simulation, mirage.sim, "
        "mirage.engine); refusing to fabricate numbers")


def call_simulation(run_simulation, policy, scenario, seed, ticks):
    try:
        result = run_simulation(policy, scenario, seed=seed, ticks=ticks)
    except TypeError as exc:
        if "ticks" not in str(exc):
            raise
        result = run_simulation(policy, scenario, seed=seed)
    if not isinstance(result, dict):
        raise RuntimeError(
            f"run_simulation({policy!r}, {scenario!r}) returned "
            f"{type(result).__name__}, expected dict")
    # Metrics are recorded verbatim; nothing is invented or backfilled.
    json.dumps(result)  # contract: JSON-serialisable; fail loudly if not
    return result


def run_bench(seed=42, ticks=200, repo_root=REPO_ROOT):
    """Run every policy x scenario on identical seeded demand."""
    run_simulation = load_run_simulation(repo_root)
    results = []
    for scenario in SCENARIOS:
        for policy in POLICIES:
            metrics = call_simulation(run_simulation, policy, scenario, seed, ticks)
            results.append({
                "policy": policy,
                "scenario": scenario,
                "metrics": metrics,
                "missing_expected_metrics": [
                    m for m in EXPECTED_METRICS if m not in metrics],
            })
    return {
        "banner": BANNER,
        "note": ("Simulation-internal comparison on identical seeded demand. "
                 "Not a security claim; losses are published, not hidden."),
        "seed": seed,
        "ticks": ticks,
        "policies": list(POLICIES),
        "scenarios": list(SCENARIOS),
        "results": results,
    }


def _parse_args(argv):
    seed, ticks, out = 42, 200, None
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg in ("-h", "--help"):
            print(BANNER)
            print(USAGE)
            raise SystemExit(0)
        if arg in ("--seed", "--ticks", "--out"):
            if i + 1 >= len(argv):
                print(f"error: {arg} needs a value\n{USAGE}", file=sys.stderr)
                raise SystemExit(1)
            value = argv[i + 1]
            i += 2
            if arg == "--out":
                out = value
            else:
                try:
                    number = int(value)
                except ValueError:
                    print(f"error: {arg} must be an integer, got {value!r}",
                          file=sys.stderr)
                    raise SystemExit(1)
                if arg == "--seed":
                    seed = number
                else:
                    ticks = number
            continue
        print(f"error: unknown argument {arg!r}\n{USAGE}", file=sys.stderr)
        raise SystemExit(1)
    if ticks <= 0:
        print("error: --ticks must be positive", file=sys.stderr)
        raise SystemExit(1)
    return seed, ticks, out


def main(argv=None, print_banner=True):
    seed, ticks, out = _parse_args(sys.argv[1:] if argv is None else argv)
    if print_banner:
        print(BANNER)
    try:
        payload = run_bench(seed=seed, ticks=ticks)
    except CoreMissing as exc:
        print(f"refusing to fabricate benchmark numbers: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"error: benchmark failed: {exc}", file=sys.stderr)
        return 1
    out_path = out or os.path.join(REPO_ROOT, "bench", "results.json")
    try:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, sort_keys=True)
            fh.write("\n")
    except OSError as exc:
        print(f"error: cannot write {out_path}: {exc}", file=sys.stderr)
        return 1
    for row in payload["results"]:
        m = row["metrics"]
        print(f"{row['scenario']:>15} {row['policy']:>16} "
              f"overhead={m.get('overhead_ratio', '?')} "
              f"believability={m.get('decoy_believability', '?')} "
              f"detection={m.get('detection_probability', '?')} "
              f"metadata_leak={m.get('metadata_leak', '?')}")
    print(f"wrote {out_path} (seed={seed}, ticks={ticks}, "
          f"{len(payload['results'])} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
