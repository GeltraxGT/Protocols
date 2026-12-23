#!/usr/bin/env python3
"""Benchmark runner for Quorum Protocol (RESEARCH TOY).

Imports quorum.sim.run_benchmark from the simulation core. If the core is
absent, exits 2 and refuses to fabricate results. By default prints JSON
to stdout; with --write, writes bench/results.json instead.

Exit codes: 0 success, 2 refusal (core absent), 1 other failure.
"""
import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def load_run_benchmark():
    """Return run_benchmark, or None if the simulation core is absent."""
    try:
        from quorum.sim import run_benchmark
    except ImportError:
        return None
    return run_benchmark


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="bench.py",
        description=(
            "Run the Quorum Protocol benchmark (RESEARCH TOY). "
            "Prints JSON by default; --write writes bench/results.json. "
            "Refuses (exit 2) if the simulation core is absent."
        ),
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="write results to bench/results.json instead of printing",
    )
    args = parser.parse_args(argv)

    run_benchmark = load_run_benchmark()
    if run_benchmark is None:
        print(
            "refusing to fabricate benchmark results: "
            "quorum.sim.run_benchmark is not available "
            "(simulation core absent on this branch)",
            file=sys.stderr,
        )
        return 2

    try:
        results = run_benchmark()
    except Exception as exc:  # core present but failed: report, don't invent
        print(f"benchmark failed: {exc!r}", file=sys.stderr)
        return 1

    text = json.dumps(results, indent=2, sort_keys=True)
    if args.write:
        out = REPO_ROOT / "bench" / "results.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        print(f"wrote {out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
