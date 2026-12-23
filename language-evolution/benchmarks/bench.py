#!/usr/bin/env python3
"""Benchmark: evolved-isolated vs evolved-mixing vs fixed protocol.

Each scenario's final-generation metrics are averaged over at least 5 seeds
by actually running the simulation.  Writes ``benchmarks/results.json``
(or ``--output``) and prints a table.

No fabricated numbers: if the core module (Slice A) is missing, this exits
2 without writing any results file.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import langevo.core  # noqa: F401  (presence check only)
    from langevo.sim import run_benchmark
except ImportError as exc:
    print(f"error: core simulation unavailable ({exc}); "
          "refusing to write benchmark results", file=sys.stderr)
    sys.exit(2)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=5,
                        help="seeds to average (minimum 5)")
    parser.add_argument("--generations", type=int, default=40)
    parser.add_argument(
        "--output",
        default=os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "results.json"),
        help="where to write the JSON results",
    )
    args = parser.parse_args(argv)
    if args.seeds < 5:
        print("error: --seeds must be at least 5", file=sys.stderr)
        return 2
    try:
        table = run_benchmark(seeds=args.seeds, generations=args.generations)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(table, fh, indent=2)
        fh.write("\n")

    def _fmt(value) -> str:
        return "  n/a" if value is None else f"{value:5.3f}"

    print(f"seeds={table['seeds']} generations={table['generations']}")
    print("scenario           success  cross  dialect  transl  coverage  "
          "mean_len  distinct")
    for scenario in table["scenarios"]:
        m = scenario["final_mean"]
        print(
            f"{scenario['name']:<18} {_fmt(m['success'])}  "
            f"{_fmt(m['cross_success'])}  {_fmt(m['dialect_distance'])}  "
            f"{_fmt(m['translation_success'])}  {_fmt(m['coverage'])}   "
            f"{m['mean_code_length']:7.3f}  "
            f"{m['distinct_codes_per_meaning']:7.3f}"
        )
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
