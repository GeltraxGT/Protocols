#!/usr/bin/env python3
"""Run the Aegis benchmark via aegis.core and write bench/results.json.

RESEARCH TOY — simulation only. Not cryptography.

Refuses (exit 2) rather than fabricating results when the core package
(slice A) is not present. Set AEGIS_FORCE_NO_CORE=1 to exercise the refusal
path even when core is installed; set AEGIS_CORE_PATH to a directory
containing an aegis package to import core from there (used by tests).
"""
import argparse
import importlib
import json
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_core():
    """Return the aegis.core module, or None if unavailable."""
    if os.environ.get("AEGIS_FORCE_NO_CORE") == "1":
        return None
    core_path = os.environ.get("AEGIS_CORE_PATH")
    if core_path:
        sys.path.insert(0, core_path)
    elif str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    try:
        return importlib.import_module("aegis.core")
    except Exception:
        return None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42,
                        help="benchmark seed (default 42)")
    parser.add_argument("--output", default=str(REPO_ROOT / "bench" / "results.json"),
                        help="where to write results JSON")
    args = parser.parse_args(argv)

    core = load_core()
    run_benchmark = getattr(core, "run_benchmark", None) if core else None
    if run_benchmark is None:
        print("refusing to fabricate benchmark results: aegis.core "
              "(slice A) is not available", file=sys.stderr)
        return 2
    try:
        try:
            results = run_benchmark(seed=args.seed)
        except TypeError:
            results = run_benchmark()
    except Exception as exc:  # core present but failed: honest error, exit 1
        print(f"benchmark failed: {exc}", file=sys.stderr)
        return 1
    try:
        text = json.dumps(results, indent=2, sort_keys=True) + "\n"
    except (TypeError, ValueError) as exc:
        print(f"benchmark results are not JSON-serialisable: {exc}",
              file=sys.stderr)
        return 1
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)
    print(f"wrote {out} (modelled simulation results, seed={args.seed})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
