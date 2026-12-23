"""Slice B tests: SPEC, benchmark and CLI.

These must pass both without the simulation core (Slice A) present —
refusal paths — and with it. Refusal is forced deterministically via
the BONSAI_FORCE_NO_CORE=1 seam honoured by bench/bench.py and
bin/bonsai. A fake core (injected object for the bench module, fake
package on PYTHONPATH for the CLI) exercises the success paths without
depending on Slice A; no fabricated results.json is ever committed —
fake-core output goes to a temp directory.
"""

import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
BENCH_PY = ROOT / "bench" / "bench.py"
CLI = ROOT / "bin" / "bonsai"
RESULTS = ROOT / "bench" / "results.json"

HEADLINE_METRICS = (
    "final_size", "peak_size", "mean_size", "final_health", "min_health",
    "delivered_value", "rejected_value", "pruned_value",
    "maintenance_cost", "pruning_cost", "repot_count", "rewrite_count",
    "incidents", "total_cost", "cost_per_value", "value_per_size",
)


def load_bench_module():
    spec = importlib.util.spec_from_file_location("bonsai_bench", BENCH_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fake_run(policy, scenario, seed=42):
    """Deterministic fake core run: every metric is a known function."""
    base = {"bonsai": 10.0, "unpruned": 20.0, "rewrite": 30.0}[policy]
    run = {"policy": policy, "scenario": scenario, "seed": seed,
           "ticks": 4, "pruned_count": 1, "final_branches": 3,
           "history": [{"tick": t, "season": "growth", "size": base,
                        "branches": 3, "health": 0.9, "value": base,
                        "cost": 1.0, "pruned": 0.0, "root_bound": 0.5}
                       for t in range(4)]}
    for i, metric in enumerate(HEADLINE_METRICS):
        run[metric] = base + i + seed
    return run


def make_fake_core():
    core = types.SimpleNamespace()
    core.POLICIES = ("bonsai", "unpruned", "rewrite")
    core.SCENARIOS = {"steady_pressure": {}, "feature_flood": {}}
    core.run_simulation = fake_run
    return core


FAKE_CORE_SOURCE = '''
POLICIES = ("bonsai", "unpruned", "rewrite")
SCENARIOS = {"steady_pressure": {}, "feature_flood": {}}
METRICS = %r


def run_simulation(policy, scenario, seed=42):
    if policy not in POLICIES:
        raise ValueError("unknown policy %%r" %% policy)
    if scenario not in SCENARIOS:
        raise ValueError("unknown scenario %%r" %% scenario)
    run = {"policy": policy, "scenario": scenario, "seed": seed,
           "ticks": 4, "pruned_count": 1, "final_branches": 3,
           "history": [{"tick": t, "season": "growth", "size": 10.0,
                        "branches": 3, "health": 0.9, "value": 10.0,
                        "cost": 1.0, "pruned": 0.0, "root_bound": 0.5}
                       for t in range(4)]}
    for i, metric in enumerate(METRICS):
        run[metric] = 10.0 + i + seed
    return run
''' % (HEADLINE_METRICS,)


def run_cli(args, env_extra=None):
    env = dict(os.environ)
    if env_extra:
        env.update(env_extra)
    return subprocess.run([sys.executable, str(CLI)] + args,
                          capture_output=True, text=True, env=env)


class SpecTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = (ROOT / "SPEC.md").read_text()

    def test_explicitly_not_ietf(self):
        self.assertIn("not an IETF", self.spec)
        self.assertIn("no RFC number", self.spec)

    def test_simulation_labelled(self):
        self.assertIn("Simulation label", self.spec)

    def test_required_sections(self):
        for phrase in ("pruning protocol", "Wiring", "Repotting",
                       "Root pruning", "Seasons", "Measurement rules"):
            self.assertIn(phrase, self.spec)

    def test_abuse_cases_named(self):
        for phrase in ("Feature stuffing", "Value lying",
                       "Pruning as politics", "Pot-size gaming"):
            self.assertIn(phrase, self.spec)

    def test_honest_limits(self):
        self.assertIn("Honest limits", self.spec)
        self.assertIn("It is a simulation", self.spec)


class CliUsageTest(unittest.TestCase):
    def test_no_args_is_usage_exit_2(self):
        proc = run_cli([])
        self.assertEqual(proc.returncode, 2)
        self.assertIn("usage:", proc.stderr)

    def test_bad_command_exit_2(self):
        proc = run_cli(["frobnicate"])
        self.assertEqual(proc.returncode, 2)
        self.assertIn("unknown command", proc.stderr)

    def test_bad_seed_exit_2(self):
        proc = run_cli(["sim", "--seed", "notanint"])
        self.assertEqual(proc.returncode, 2)

    def test_unknown_option_exit_2(self):
        proc = run_cli(["sim", "--warp", "9"])
        self.assertEqual(proc.returncode, 2)

    def test_missing_option_value_exit_2(self):
        proc = run_cli(["sim", "--policy"])
        self.assertEqual(proc.returncode, 2)

    def test_bench_rejects_arguments(self):
        proc = run_cli(["bench", "--seed", "1"])
        self.assertEqual(proc.returncode, 2)

    def test_help_exit_0(self):
        proc = run_cli(["--help"])
        self.assertEqual(proc.returncode, 0)
        self.assertIn("usage:", proc.stdout)

    def test_executable_bit(self):
        self.assertTrue(os.access(CLI, os.X_OK),
                        "bin/bonsai must be executable")


class RefusalWithoutCoreTest(unittest.TestCase):
    """BONSAI_FORCE_NO_CORE=1 simulates Slice A not having landed."""

    ENV = {"BONSAI_FORCE_NO_CORE": "1"}

    def test_cli_demo_refuses(self):
        proc = run_cli(["demo"], self.ENV)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("core not found", proc.stderr)

    def test_cli_sim_refuses(self):
        proc = run_cli(["sim", "--policy", "bonsai"], self.ENV)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("Refusing", proc.stderr)

    def test_cli_bench_refuses_and_writes_nothing(self):
        before = RESULTS.read_bytes() if RESULTS.exists() else None
        proc = run_cli(["bench"], self.ENV)
        self.assertEqual(proc.returncode, 2)
        after = RESULTS.read_bytes() if RESULTS.exists() else None
        self.assertEqual(before, after,
                         "refused bench must not create/modify results.json")

    def test_bench_script_refuses_and_writes_nothing(self):
        before = RESULTS.read_bytes() if RESULTS.exists() else None
        env = dict(os.environ, **self.ENV)
        proc = subprocess.run([sys.executable, str(BENCH_PY)],
                              capture_output=True, text=True, env=env)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("nothing fabricated", proc.stderr)
        after = RESULTS.read_bytes() if RESULTS.exists() else None
        self.assertEqual(before, after)

    def test_bench_module_refusal(self):
        bench = load_bench_module()
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "results.json"
            with mock.patch.dict(os.environ, self.ENV):
                self.assertIsNone(bench.load_core())
                self.assertEqual(bench.main([], out_path=out), 2)
            self.assertFalse(out.exists())

    def test_bench_module_usage(self):
        bench = load_bench_module()
        self.assertEqual(bench.main(["--nope"]), 2)


class BenchWithFakeCoreTest(unittest.TestCase):
    def test_results_structure_and_means(self):
        bench = load_bench_module()
        self.assertGreaterEqual(len(bench.SEEDS), 5)
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "results.json"
            payload = bench.run_bench(make_fake_core(), out_path=out)
            on_disk = json.loads(out.read_text())
        self.assertEqual(payload, on_disk)
        self.assertTrue(payload["simulation"])
        self.assertIn("not real", payload["label"])
        self.assertEqual(payload["seeds"], list(bench.SEEDS))
        self.assertEqual(payload["policies"],
                         ["bonsai", "unpruned", "rewrite"])
        self.assertEqual(sorted(payload["scenarios"]),
                         ["feature_flood", "steady_pressure"])
        self.assertEqual(payload["metrics"], list(HEADLINE_METRICS))
        mean_seed = sum(bench.SEEDS) / len(bench.SEEDS)
        for scenario in payload["scenarios"]:
            for policy, base in (("bonsai", 10.0), ("unpruned", 20.0),
                                 ("rewrite", 30.0)):
                cell = payload["results"][scenario][policy]
                self.assertEqual(cell["runs"], len(bench.SEEDS))
                for i, metric in enumerate(HEADLINE_METRICS):
                    self.assertAlmostEqual(cell[metric],
                                           base + i + mean_seed)

    def test_main_with_injected_core_exit_0(self):
        bench = load_bench_module()
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "results.json"
            code = bench.main([], core=make_fake_core(), out_path=out)
            self.assertEqual(code, 0)
            self.assertTrue(out.exists())

    def test_core_error_exit_1_writes_nothing(self):
        bench = load_bench_module()
        core = make_fake_core()

        def boom(policy, scenario, seed=42):
            raise RuntimeError("core exploded")

        core.run_simulation = boom
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "results.json"
            self.assertEqual(bench.main([], core=core, out_path=out), 1)
            self.assertFalse(out.exists())


class CliWithFakeCoreTest(unittest.TestCase):
    """Fake bonsai package on PYTHONPATH stands in for Slice A."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        pkg = pathlib.Path(cls.tmp.name) / "bonsai"
        pkg.mkdir()
        (pkg / "__init__.py").write_text("")
        (pkg / "core.py").write_text(FAKE_CORE_SOURCE)
        cls.env = {"PYTHONPATH": cls.tmp.name}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_sim_success(self):
        proc = run_cli(["sim", "--policy", "unpruned",
                        "--scenario", "feature_flood", "--seed", "7"],
                       self.env)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Simulation", proc.stdout)
        self.assertIn("policy=unpruned", proc.stdout)
        self.assertIn("scenario=feature_flood", proc.stdout)
        self.assertIn("seed=7", proc.stdout)
        self.assertIn("delivered value", proc.stdout)

    def test_sim_defaults(self):
        proc = run_cli(["sim"], self.env)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("policy=bonsai", proc.stdout)
        self.assertIn("scenario=steady_pressure", proc.stdout)
        self.assertIn("seed=42", proc.stdout)

    def test_demo_compares_all_policies(self):
        proc = run_cli(["demo", "--seed", "3"], self.env)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for policy in ("bonsai", "unpruned", "rewrite"):
            self.assertIn("[%s]" % policy, proc.stdout)

    def test_unknown_policy_exit_2(self):
        proc = run_cli(["sim", "--policy", "chainsaw"], self.env)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("unknown policy", proc.stderr)

    def test_unknown_scenario_exit_2(self):
        proc = run_cli(["sim", "--scenario", "moon"], self.env)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("unknown scenario", proc.stderr)


if __name__ == "__main__":
    unittest.main()
