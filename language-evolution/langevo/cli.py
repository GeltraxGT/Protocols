"""Command-line interface: ``langevo demo|bench``.

Also runnable as ``python3 -m langevo.cli``.  Exit codes: 0 ok,
2 usage error, 1 runtime error.
"""

from __future__ import annotations

import argparse
import json
import sys

from .sim import run_benchmark, run_simulation


def _fmt(value) -> str:
    return "  n/a" if value is None else f"{value:5.3f}"


def _demo(args: argparse.Namespace) -> int:
    result = run_simulation(
        seed=args.seed,
        generations=args.generations,
        communities=args.communities,
        agents_per=args.agents_per,
        cross_rate=args.cross_rate,
        fixed=args.fixed,
    )
    cfg = result["config"]
    print(
        f"Language Evolution demo: seed={cfg['seed']} "
        f"communities={cfg['communities']} agents/community={cfg['agents_per']} "
        f"meanings={cfg['n_meanings']} cross_rate={cfg['cross_rate']} "
        f"fixed={cfg['fixed']}"
    )
    print(
        "gen  success  cross  dialect  transl  coverage  mean_len  distinct"
    )
    rows = result["history"]
    # Short table: every generation when few, otherwise a stride that
    # always includes the first and last generation.
    stride = 1 if len(rows) <= 20 else max(1, len(rows) // 20)
    shown = rows[::stride]
    if shown[-1] is not rows[-1]:
        shown = shown + [rows[-1]]
    for row in shown:
        print(
            f"{row['generation']:3d}  {_fmt(row['success'])}  "
            f"{_fmt(row['cross_success'])}  {_fmt(row['dialect_distance'])}  "
            f"{_fmt(row['translation_success'])}  {_fmt(row['coverage'])}   "
            f"{row['mean_code_length']:7.3f}  "
            f"{row['distinct_codes_per_meaning']:7.3f}"
        )
    print("\nExample dialect codes (majority lexicon per community):")
    meanings = cfg["meanings"][:8]
    for community, lexicon in result["lexicons"].items():
        examples = ", ".join(
            f"{m}={lexicon.get(m, '?')}" for m in meanings
        )
        print(f"  {community}: {examples}")
    summary = result["summary"]
    print(
        f"\nFinal success {summary['final_success']:.3f}, "
        f"dialect distance {summary['final_dialect_distance']:.3f}, "
        f"translation success {summary['final_translation_success']:.3f}."
    )
    return 0


def _bench(args: argparse.Namespace) -> int:
    if args.seeds < 5:
        print("bench requires --seeds >= 5 (averaged scenarios)", file=sys.stderr)
        return 2
    table = run_benchmark(seeds=args.seeds, generations=args.generations)
    print(json.dumps(table, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="langevo",
        description="Agents evolve their own protocol language (simulation).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    demo = sub.add_parser("demo", help="run one simulation and print a table")
    demo.add_argument("--seed", type=int, default=42)
    demo.add_argument("--generations", type=int, default=40)
    demo.add_argument("--communities", type=int, default=2)
    demo.add_argument("--agents-per", type=int, default=12)
    demo.add_argument("--cross-rate", type=float, default=0.05)
    demo.add_argument("--fixed", action="store_true",
                      help="fixed preassigned protocol baseline")
    demo.set_defaults(func=_demo)

    bench = sub.add_parser("bench", help="print JSON table of scenarios")
    bench.add_argument("--seeds", type=int, default=5)
    bench.add_argument("--generations", type=int, default=40)
    bench.set_defaults(func=_bench)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)  # argparse exits 2 on usage errors
    try:
        return args.func(args)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
