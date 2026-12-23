"""Slice B tests: SPEC presence, benchmark aggregation/matrix, CLI codes.

Core-dependent paths skip when pollinator/sim.py is absent (Slice A not
merged yet); the absent-core refusal paths are tested instead. Synthetic
run dicts below unit-test aggregation only -- they are never written to
bench/results.json.
"""
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLI = os.path.join(ROOT, "bin", "pollinator")


def load_benchmark():
    path = os.path.join(ROOT, "bench", "benchmark.py")
    spec = importlib.util.spec_from_file_location("pollinator_benchmark",
                                                  path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bench = load_benchmark()

try:
    from pollinator.sim import Simulation  # noqa: F401
    CORE_PRESENT = True
except ImportError:
    CORE_PRESENT = False


def fake_run(**over):
    run = {
        "policy": "selective", "registry": False, "seed": 1, "ticks": 200,
        "coverage": 1.0, "time_to_90": 50, "contamination_rate": 0.0,
        "cross_pollinations": 10, "rejections": 5, "accepted": 100,
        "mean_knowledge": 3.0,
    }
    run.update(over)
    return run


class FakeSimulation:
    """Deterministic stand-in with the CONTRACT API, for matrix shape."""

    def __init__(self, seed=42, policy="selective", contaminant=True,
                 registry=False, **kw):
        self.seed, self.policy = seed, policy
        self.contaminant, self.registry = contaminant, registry

    def run(self):
        return fake_run(policy=self.policy, registry=self.registry,
                        seed=self.seed)


class TestAggregate(unittest.TestCase):
    def test_means_and_time_to_90(self):
        runs = [fake_run(coverage=0.8, time_to_90=40),
                fake_run(coverage=1.0, time_to_90=None),
                fake_run(coverage=0.9, time_to_90=60)]
        s = bench.aggregate(runs)
        self.assertEqual(s["n_runs"], 3)
        self.assertAlmostEqual(s["mean_coverage"], 0.9)
        # Averaged over reached runs only, fraction reported alongside.
        self.assertAlmostEqual(s["mean_time_to_90"], 50.0)
        self.assertAlmostEqual(s["time_to_90_reached_fraction"], 2 / 3)

    def test_never_reached(self):
        s = bench.aggregate([fake_run(time_to_90=None)])
        self.assertIsNone(s["mean_time_to_90"])
        self.assertEqual(s["time_to_90_reached_fraction"], 0.0)

    def test_empty_refused(self):
        with self.assertRaises(ValueError):
            bench.aggregate([])


class TestMatrix(unittest.TestCase):
    def test_full_matrix_shape(self):
        data = bench.run_benchmark(FakeSimulation, seeds=[1, 2, 3, 4, 5])
        self.assertTrue(data["simulation"])
        # 4 configs (open/selective/strict/registry) x contaminant on/off
        self.assertEqual(len(data["results"]), 8)
        labels = {(c["config"], c["contaminant"]) for c in data["results"]}
        self.assertEqual(len(labels), 8)
        for cell in data["results"]:
            self.assertEqual(len(cell["runs"]), 5)
            for key in ("mean_coverage", "mean_time_to_90",
                        "mean_contamination_rate",
                        "mean_cross_pollinations", "mean_rejections"):
                self.assertIn(key, cell["summary"])
        registry = [c for c in data["results"]
                    if c["config"] == "registry"]
        self.assertTrue(all(c["registry"] for c in registry))

    def test_fewer_than_five_seeds_refused(self):
        with self.assertRaises(ValueError):
            bench.run_benchmark(FakeSimulation, seeds=[1, 2, 3])

    def test_malformed_run_refused(self):
        class Broken(FakeSimulation):
            def run(self):
                return {"coverage": 1.0}
        with self.assertRaises(ValueError):
            bench.run_benchmark(Broken, seeds=[1, 2, 3, 4, 5])


class TestSpec(unittest.TestCase):
    def test_spec_exists_and_is_honest(self):
        with open(os.path.join(ROOT, "SPEC.md"), encoding="utf-8") as fh:
            text = fh.read()
        for phrase in ("NOT an IETF", "open", "selective", "strict",
                       "mimic", "unobservable", "registry",
                       "Honest limits"):
            self.assertIn(phrase, text)


def run_cli(*args):
    return subprocess.run([sys.executable, CLI, *args],
                          capture_output=True, text=True, cwd=ROOT)


class TestCliUsage(unittest.TestCase):
    def test_no_args_exit_1(self):
        self.assertEqual(run_cli().returncode, 1)

    def test_invalid_command_exit_1(self):
        self.assertEqual(run_cli("frobnicate").returncode, 1)

    def test_invalid_demo_arg_exit_1(self):
        self.assertEqual(run_cli("demo", "--policy", "yolo").returncode, 1)
        self.assertEqual(run_cli("demo", "--seed", "abc").returncode, 1)

    def test_help_exit_0(self):
        self.assertEqual(run_cli("--help").returncode, 0)
        self.assertEqual(run_cli("demo", "--help").returncode, 0)

    def test_bench_too_few_seeds_exit_1(self):
        self.assertEqual(run_cli("bench", "--seeds", "2").returncode, 1)


@unittest.skipIf(CORE_PRESENT, "core present: refusal path not applicable")
class TestCoreAbsentRefusal(unittest.TestCase):
    def test_demo_exit_2(self):
        r = run_cli("demo")
        self.assertEqual(r.returncode, 2)
        self.assertIn("core absent", r.stderr)

    def test_bench_exit_2_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "results.json")
            r = run_cli("bench", "--out", out)
            self.assertEqual(r.returncode, 2)
            self.assertFalse(os.path.exists(out))

    def test_benchmark_main_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "results.json")
            self.assertEqual(bench.main(["--out", out]), 2)
            self.assertFalse(os.path.exists(out))


@unittest.skipUnless(CORE_PRESENT, "core absent: Slice A not merged yet")
class TestCorePresent(unittest.TestCase):
    def test_demo_exit_0(self):
        r = run_cli("demo")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("coverage", r.stdout)

    def test_bench_writes_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "results.json")
            r = run_cli("bench", "--seeds", "5", "--out", out)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue(os.path.exists(out))


if __name__ == "__main__":
    unittest.main()
