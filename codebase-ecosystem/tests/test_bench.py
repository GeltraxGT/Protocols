"""Slice B tests: benchmark structure/determinism and CLI exit codes.

Import-safe: bench/benchmark.py is loaded by path (bench is not a package)
and importing it runs nothing. These tests pass with or without the core
(Slice A): the engine is either "real" or the marked "stub" fallback.
"""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BENCH_PATH = os.path.join(REPO_ROOT, "bench", "benchmark.py")
CLI_PATH = os.path.join(REPO_ROOT, "bin", "ecosystem")
SPEC_PATH = os.path.join(REPO_ROOT, "SPEC.md")


def load_benchmark():
    spec = importlib.util.spec_from_file_location("ecosystem_benchmark",
                                                  BENCH_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bench = load_benchmark()


class BenchmarkStructure(unittest.TestCase):
    def test_engine_is_marked_real_or_stub(self):
        self.assertIn(bench.ENGINE, ("real", "stub"))

    def test_run_benchmark_shape_and_ranges(self):
        results = bench.run_benchmark(seeds=(42, 7), generations=20, n=30)
        self.assertEqual(results["engine"], bench.ENGINE)
        self.assertEqual(results["seeds"], [42, 7])
        self.assertEqual(results["generations"], 20)
        self.assertEqual(results["n"], 30)
        for label in ("managed", "static"):
            self.assertIn(label, results)
            per_seed = results[label]["per_seed"]
            self.assertEqual([r["seed"] for r in per_seed], [42, 7])
            for entry in [r["final"] for r in per_seed] + \
                    [results[label]["mean_final"]]:
                self.assertEqual(
                    set(entry),
                    {"dead_fraction", "change_cost", "diversity",
                     "population"})
                self.assertGreaterEqual(entry["dead_fraction"], 0.0)
                self.assertLessEqual(entry["dead_fraction"], 1.0)
                self.assertGreaterEqual(entry["change_cost"], 0.0)
                self.assertGreaterEqual(entry["diversity"], 0.0)
                self.assertGreater(entry["population"], 0)

    def test_deterministic(self):
        first = bench.run_benchmark(seeds=(42, 7), generations=20, n=30)
        second = bench.run_benchmark(seeds=(42, 7), generations=20, n=30)
        self.assertEqual(first, second)

    def test_summarise_rejects_empty_and_incomplete(self):
        with self.assertRaises(ValueError):
            bench.summarise([])
        with self.assertRaises(KeyError):
            bench.summarise([{"dead_fraction": 0.1}])

    def test_write_results_roundtrip(self):
        results = bench.run_benchmark(seeds=(42,), generations=5, n=20)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "results.json")
            bench.write_results(results, path)
            with open(path, encoding="utf-8") as fh:
                loaded = json.load(fh)
        self.assertEqual(loaded, results)
        self.assertIn(loaded["engine"], ("real", "stub"))

    def test_format_table_mentions_both_regimes(self):
        results = bench.run_benchmark(seeds=(42,), generations=5, n=20)
        table = bench.format_table(results)
        for token in ("managed", "static", "dead_fraction", "change_cost",
                      "diversity", "population", bench.ENGINE):
            self.assertIn(token, table)

    def test_main_writes_to_given_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "results.json")
            self.assertEqual(bench.main([], output_path=path), 0)
            with open(path, encoding="utf-8") as fh:
                loaded = json.load(fh)
        self.assertEqual(loaded["seeds"], list(bench.DEFAULT_SEEDS))


class Cli(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, CLI_PATH, *args],
                              capture_output=True, text=True, timeout=60)

    def test_demo_exit_0(self):
        proc = self.run_cli("demo")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("managed", proc.stdout)
        self.assertIn("static", proc.stdout)

    def test_usage_errors_exit_2(self):
        for args in ((), ("bogus",), ("demo", "extra")):
            proc = self.run_cli(*args)
            self.assertEqual(proc.returncode, 2, args)
            self.assertIn("usage", proc.stderr)

    def test_help_exit_0(self):
        proc = self.run_cli("--help")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("usage", proc.stdout)


class Spec(unittest.TestCase):
    def test_spec_covers_contract_topics(self):
        with open(SPEC_PATH, encoding="utf-8") as fh:
            spec = fh.read().lower()
        for token in ("organism", "fitness", "starvation", "reproduction",
                      "mutation", "speciation", "cooperation",
                      "carrying capacity", "managed", "static",
                      "dead_fraction", "diversity", "change_cost",
                      "honest limits", "not"):
            self.assertIn(token, spec)


if __name__ == "__main__":
    unittest.main()
