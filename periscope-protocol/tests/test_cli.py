import importlib.util
import json
import os
import subprocess
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLI = os.path.join(REPO, "bin", "periscope")
BENCH = os.path.join(REPO, "bench", "bench.py")


def load_bench():
    spec = importlib.util.spec_from_file_location("periscope_bench", BENCH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def core_present():
    try:
        load_bench().load_core()
        return True
    except Exception:
        return False


def run_cli(*args):
    return subprocess.run([sys.executable, CLI, *args],
                          capture_output=True, text=True, cwd=REPO)


class TestCliSurface(unittest.TestCase):
    def test_help_exits_zero(self):
        proc = run_cli("--help")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for word in ("demo", "bench", "sim"):
            self.assertIn(word, proc.stdout)

    def test_no_command_is_usage_error(self):
        self.assertEqual(run_cli().returncode, 1)

    def test_bad_policy_is_usage_error(self):
        proc = run_cli("sim", "--policy", "telepathy")
        self.assertNotEqual(proc.returncode, 0)

    def test_cli_is_executable(self):
        self.assertTrue(os.access(CLI, os.X_OK), "bin/periscope not +x")


class TestCoreAbsentRefusal(unittest.TestCase):
    """Refusal paths; skipped once slice A core lands (then they must
    succeed instead — see TestWithCore)."""

    def setUp(self):
        if core_present():
            self.skipTest("core present; refusal paths not applicable")

    def test_sim_refuses_exit_2(self):
        proc = run_cli("sim", "--policy", "periscope",
                       "--scenario", "obstructed", "--seed", "1")
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("refusing", proc.stderr)

    def test_demo_refuses_exit_2(self):
        self.assertEqual(run_cli("demo").returncode, 2)

    def test_bench_refuses_and_writes_nothing(self):
        results = os.path.join(REPO, "bench", "results.json")
        before = os.path.exists(results)
        proc = subprocess.run([sys.executable, BENCH], capture_output=True,
                              text=True, cwd=REPO)
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        if not before:
            self.assertFalse(os.path.exists(results),
                             "bench fabricated results.json without core")
        proc2 = run_cli("bench")
        self.assertEqual(proc2.returncode, 2)


class TestAdapter(unittest.TestCase):
    """Adapter logic tested against a fake core (not fabricated results:
    this only exercises normalisation/aggregation code paths)."""

    def test_normalize_aliases(self):
        bench = load_bench()
        out = bench.normalize({"coverage_fraction": 0.5, "latency": 3,
                               "exposure": 10, "spotted_count": 2,
                               "mean_staleness": 4.5, "sweep_count": 7,
                               "extra_metric": 1, "label": "x"})
        self.assertEqual(out["coverage"], 0.5)
        self.assertEqual(out["detection_latency"], 3)
        self.assertEqual(out["exposure_ticks"], 10)
        self.assertEqual(out["spotted"], 2)
        self.assertEqual(out["staleness"], 4.5)
        self.assertEqual(out["sweeps"], 7)
        self.assertEqual(out["extra_metric"], 1)
        self.assertNotIn("label", out)

    def test_matrix_shape_and_means(self):
        bench = load_bench()

        def fake(policy, scenario, seed=0):
            return {"coverage": seed / 10.0, "spotted": 1}

        results = bench.run_matrix(fake, policies=["periscope"],
                                   scenarios=["open"], seeds=[1, 2, 3])
        cell = results["open"]["periscope"]
        self.assertEqual(len(cell["per_seed"]), 3)
        self.assertAlmostEqual(cell["mean"]["coverage"], 0.2)
        json.dumps(results)  # must be JSON-serialisable

    def test_policy_scenario_matrix_complete(self):
        bench = load_bench()
        self.assertEqual(bench.POLICIES, ["periscope", "periscope_peek",
                                          "direct", "fixed_mirror"])
        self.assertEqual(bench.SCENARIOS, ["open", "obstructed", "watchful",
                                           "busy", "sparse", "glint"])
        self.assertGreaterEqual(len(bench.SEEDS), 3)


class TestWithCore(unittest.TestCase):
    def setUp(self):
        if not core_present():
            self.skipTest("core absent (slice A not merged yet)")

    def test_sim_json_exit_zero(self):
        proc = run_cli("sim", "--policy", "periscope",
                       "--scenario", "obstructed", "--seed", "1")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["policy"], "periscope")
        self.assertIn("metrics", payload)

    def test_demo_exit_zero(self):
        proc = run_cli("demo")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("research toy", proc.stdout.lower())


if __name__ == "__main__":
    unittest.main()
