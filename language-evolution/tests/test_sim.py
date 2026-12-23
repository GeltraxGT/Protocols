import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from langevo.cli import main as cli_main
from langevo.sim import default_meanings, run_benchmark, run_simulation

SMALL = dict(generations=6, agents_per=6, interactions_per_generation=200)


class DefaultMeaningsTest(unittest.TestCase):
    def test_default_count_unique(self):
        meanings = default_meanings()
        self.assertEqual(len(meanings), 24)
        self.assertEqual(len(set(meanings)), 24)
        self.assertEqual(meanings[0], "red-circle")

    def test_larger_than_base_stays_unique(self):
        meanings = default_meanings(100)
        self.assertEqual(len(set(meanings)), 100)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            default_meanings(0)


class RunSimulationTest(unittest.TestCase):
    def test_shape_and_keys(self):
        result = run_simulation(seed=1, **SMALL)
        self.assertEqual(result["config"]["seed"], 1)
        self.assertEqual(len(result["history"]), SMALL["generations"])
        self.assertEqual(result["final"], result["history"][-1])
        for row in result["history"]:
            for key in ("generation", "success", "cross_success",
                        "mean_code_length", "distinct_codes_per_meaning",
                        "coverage", "dialect_distance", "translation_success"):
                self.assertIn(key, row)
            self.assertTrue(0.0 <= row["success"] <= 1.0)
            self.assertTrue(0.0 <= row["dialect_distance"] <= 1.0)
            self.assertTrue(0.0 <= row["translation_success"] <= 1.0)
            self.assertTrue(0.0 <= row["coverage"] <= 1.0)
        self.assertIn("final_success", result["summary"])

    def test_deterministic_per_seed(self):
        a = run_simulation(seed=7, **SMALL)
        b = run_simulation(seed=7, **SMALL)
        self.assertEqual(a["history"], b["history"])
        self.assertEqual(a["lexicons"], b["lexicons"])

    def test_different_seed_differs(self):
        a = run_simulation(seed=7, **SMALL)
        b = run_simulation(seed=8, **SMALL)
        self.assertNotEqual(a["history"], b["history"])

    def test_no_cross_talk_means_no_cross_success(self):
        result = run_simulation(seed=3, cross_rate=0.0, **SMALL)
        self.assertTrue(all(r["cross_success"] is None
                            for r in result["history"]))

    def test_single_community(self):
        result = run_simulation(seed=3, communities=1, **SMALL)
        self.assertTrue(all(r["dialect_distance"] == 0.0
                            for r in result["history"]))
        self.assertTrue(all(r["cross_success"] is None
                            for r in result["history"]))

    def test_success_improves_with_learning(self):
        result = run_simulation(
            seed=42, generations=25, agents_per=12,
            interactions_per_generation=600, cross_rate=0.0)
        self.assertGreater(result["final"]["success"],
                           result["history"][0]["success"])
        self.assertGreater(result["final"]["success"], 0.7)

    def test_fixed_protocol_is_perfect(self):
        result = run_simulation(seed=5, fixed=True, cross_rate=0.2, **SMALL)
        for row in result["history"]:
            self.assertEqual(row["success"], 1.0)
            self.assertEqual(row["dialect_distance"], 0.0)
            self.assertEqual(row["translation_success"], 1.0)
            self.assertEqual(row["coverage"], 1.0)
            self.assertEqual(row["distinct_codes_per_meaning"], 1.0)
            self.assertEqual(row["mean_code_length"], 3.0)

    def test_translator_flag_is_measurement_only(self):
        a = run_simulation(seed=9, translator=False, **SMALL)
        b = run_simulation(seed=9, translator=True, **SMALL)
        self.assertEqual(a["history"], b["history"])

    def test_validation(self):
        for kwargs in (dict(generations=0), dict(communities=0),
                       dict(agents_per=1), dict(cross_rate=1.5),
                       dict(turnover=-0.1), dict(n_meanings=0)):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                run_simulation(**kwargs)


class BenchmarkTest(unittest.TestCase):
    def test_scenarios_averaged(self):
        table = run_benchmark(seeds=5, generations=4)
        self.assertEqual(len(table["seeds"]), 5)
        names = [s["name"] for s in table["scenarios"]]
        self.assertEqual(names, ["evolved-isolated", "evolved-mixing",
                                 "fixed-protocol"])
        by_name = {s["name"]: s["final_mean"] for s in table["scenarios"]}
        self.assertIsNone(by_name["evolved-isolated"]["cross_success"])
        self.assertEqual(by_name["fixed-protocol"]["success"], 1.0)
        self.assertEqual(by_name["fixed-protocol"]["dialect_distance"], 0.0)

    def test_bench_script_writes_results(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with tempfile.TemporaryDirectory() as tmp:
            output = os.path.join(tmp, "results.json")
            proc = subprocess.run(
                [sys.executable, os.path.join(root, "benchmarks", "bench.py"),
                 "--seeds", "5", "--generations", "3",
                 "--output", output],
                capture_output=True, text=True, timeout=120)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with open(output, encoding="utf-8") as fh:
                table = json.load(fh)
            self.assertEqual(len(table["scenarios"]), 3)
            self.assertIn("evolved-isolated", proc.stdout)

    def test_bench_script_rejects_few_seeds(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with tempfile.TemporaryDirectory() as tmp:
            output = os.path.join(tmp, "results.json")
            proc = subprocess.run(
                [sys.executable, os.path.join(root, "benchmarks", "bench.py"),
                 "--seeds", "2", "--output", output],
                capture_output=True, text=True, timeout=60)
            self.assertEqual(proc.returncode, 2)
            self.assertFalse(os.path.exists(output))


class CliTest(unittest.TestCase):
    def test_demo(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli_main(["demo", "--generations", "3", "--seed", "1"])
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn("success", text)
        self.assertIn("community-0", text)
        self.assertIn("red-circle=", text)

    def test_bench_json(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli_main(["bench", "--seeds", "5", "--generations", "2"])
        self.assertEqual(code, 0)
        table = json.loads(out.getvalue())
        self.assertEqual(len(table["scenarios"]), 3)

    def test_bench_too_few_seeds_is_usage(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(cli_main(["bench", "--seeds", "2"]), 2)

    def test_invalid_value_is_error(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(cli_main(["demo", "--generations", "0"]), 1)

    def test_no_command_is_usage_exit_2(self):
        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as ctx:
                cli_main([])
        self.assertEqual(ctx.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
