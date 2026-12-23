"""Slice B tests: CLI, benchmark refusal/success paths, and spec docs.

The core simulation (Slice A) may or may not be merged yet, so:
- refusal paths (exit 2, no fabricated numbers) are tested in a temp
  copy of bin/ + bench/ with no core, which works either way, plus
  in-repo when the core is genuinely absent (skipped once it lands);
- success paths are tested against a stub core in a temp copy (the
  stub's numbers are a test fixture, never published), plus against
  the real core in-repo when it is present (skipped until it lands).
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
BIN = ROOT / "bin" / "darkroom"
BENCH = ROOT / "bench" / "bench.py"

CORE_PRESENT = (ROOT / "darkroom").is_dir() or (ROOT / "darkroom.py").exists()

POLICIES = {"darkroom", "darkroom_no_postage", "directory"}
SCENARIOS = {
    "calm",
    "fast_rotation",
    "clock_skew",
    "sybil_flood",
    "observer_watch",
    "predictor",
}

STUB_CORE = '''
def run_simulation(policy, scenario, seed=1):
    # Test fixture only: echoes its inputs so tests can verify the
    # CLI/bench plumbing records core output verbatim.
    return {"stub": True, "policy": policy, "scenario": scenario,
            "seed": seed}
'''


def run(argv, cwd):
    return subprocess.run(
        argv, cwd=cwd, capture_output=True, text=True, timeout=120
    )


def run_cli(*args, cwd=ROOT, binary=None):
    return run([sys.executable, str(binary or BIN), *args], cwd=cwd)


class TempCheckout:
    """A temp copy of bin/ + bench/, optionally with a stub core."""

    def __init__(self, with_stub_core=False):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name)
        (self.root / "bin").mkdir()
        (self.root / "bench").mkdir()
        shutil.copy(BIN, self.root / "bin" / "darkroom")
        shutil.copy(BENCH, self.root / "bench" / "bench.py")
        if with_stub_core:
            pkg = self.root / "darkroom"
            pkg.mkdir()
            (pkg / "__init__.py").write_text(STUB_CORE)

    def cli(self, *args):
        return run_cli(
            *args, cwd=self.root, binary=self.root / "bin" / "darkroom"
        )

    def bench(self):
        return run(
            [sys.executable, str(self.root / "bench" / "bench.py")],
            cwd=self.root,
        )

    def cleanup(self):
        self._tmp.cleanup()


class CliUsage(unittest.TestCase):
    def test_help_exits_0(self):
        result = run_cli("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("demo", result.stdout)
        self.assertIn("bench", result.stdout)
        self.assertIn("sim", result.stdout)

    def test_no_subcommand_exits_1(self):
        self.assertEqual(run_cli().returncode, 1)

    def test_unknown_subcommand_exits_1(self):
        self.assertEqual(run_cli("frobnicate").returncode, 1)

    def test_invalid_policy_exits_1(self):
        result = run_cli("sim", "--policy", "telepathy")
        self.assertEqual(result.returncode, 1)

    def test_invalid_scenario_exits_1(self):
        result = run_cli("sim", "--scenario", "hurricane")
        self.assertEqual(result.returncode, 1)

    def test_invalid_seed_exits_1(self):
        result = run_cli("sim", "--seed", "banana")
        self.assertEqual(result.returncode, 1)

    def test_cli_is_executable(self):
        self.assertTrue(os.access(BIN, os.X_OK), "bin/darkroom must be +x")
        result = run([str(BIN), "--help"], cwd=ROOT)
        self.assertEqual(result.returncode, 0, result.stderr)


class CoreAbsentRefusal(unittest.TestCase):
    """Without the core: exit 2, an explanation, and no numbers."""

    def setUp(self):
        self.checkout = TempCheckout(with_stub_core=False)
        self.addCleanup(self.checkout.cleanup)

    def test_demo_refuses(self):
        result = self.checkout.cli("demo")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("core", result.stderr.lower())

    def test_sim_refuses(self):
        result = self.checkout.cli(
            "sim", "--policy", "directory", "--scenario", "calm"
        )
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertEqual(result.stdout.strip(), "")

    def test_cli_bench_refuses_and_writes_nothing(self):
        result = self.checkout.cli("bench")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertFalse(
            (self.checkout.root / "bench" / "results.json").exists()
        )

    def test_bench_script_refuses_and_writes_nothing(self):
        result = self.checkout.bench()
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertFalse(
            (self.checkout.root / "bench" / "results.json").exists()
        )

    @unittest.skipIf(CORE_PRESENT, "core merged; in-repo refusal n/a")
    def test_in_repo_refusal_until_core_lands(self):
        for args in (("demo",), ("sim",), ("bench",)):
            result = run_cli(*args)
            self.assertEqual(
                result.returncode, 2, f"{args}: {result.stdout} {result.stderr}"
            )
        result = run([sys.executable, str(BENCH)], cwd=ROOT)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertFalse((ROOT / "bench" / "results.json").exists())


class StubCoreSuccess(unittest.TestCase):
    """With a (stub) core: exit 0 and core output recorded verbatim."""

    def setUp(self):
        self.checkout = TempCheckout(with_stub_core=True)
        self.addCleanup(self.checkout.cleanup)

    def test_sim_prints_core_dict_as_json(self):
        result = self.checkout.cli(
            "sim", "--policy", "directory",
            "--scenario", "sybil_flood", "--seed", "7",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            json.loads(result.stdout),
            {"stub": True, "policy": "directory",
             "scenario": "sybil_flood", "seed": 7},
        )

    def test_demo_exits_0_with_banner(self):
        result = self.checkout.cli("demo")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("RESEARCH TOY", result.stdout)

    def test_bench_writes_all_combinations_verbatim(self):
        result = self.checkout.bench()
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(
            (self.checkout.root / "bench" / "results.json").read_text()
        )
        self.assertTrue(payload["research_toy"])
        self.assertEqual(set(payload["policies"]), POLICIES)
        self.assertEqual(set(payload["scenarios"]), SCENARIOS)
        combos = {
            (r["policy"], r["scenario"], r["seed"])
            for r in payload["results"]
        }
        expected = {
            (p, s, seed)
            for p in POLICIES
            for s in SCENARIOS
            for seed in payload["seeds"]
        }
        self.assertEqual(combos, expected)
        for entry in payload["results"]:
            self.assertEqual(
                entry["metrics"],
                {"stub": True, "policy": entry["policy"],
                 "scenario": entry["scenario"], "seed": entry["seed"]},
            )

    def test_cli_bench_exits_0(self):
        result = self.checkout.cli("bench")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(
            (self.checkout.root / "bench" / "results.json").exists()
        )


@unittest.skipUnless(CORE_PRESENT, "core (Slice A) not merged yet")
class RealCoreSuccess(unittest.TestCase):
    """Against the real core once Slice A lands. Bench is not run
    in-repo here: it would write bench/results.json as a test side
    effect; the stub tests above cover the bench plumbing."""

    def test_sim_exits_0_with_json_dict(self):
        result = run_cli(
            "sim", "--policy", "darkroom", "--scenario", "calm",
            "--seed", "1",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        metrics = json.loads(result.stdout)
        self.assertIsInstance(metrics, dict)
        self.assertTrue(metrics)

    def test_demo_exits_0(self):
        result = run_cli("demo")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("RESEARCH TOY", result.stdout)


class SpecDocs(unittest.TestCase):
    def read(self, name):
        path = ROOT / name
        self.assertTrue(path.exists(), f"{name} missing")
        return path.read_text()

    def test_spec_is_rfc_style_but_explicitly_not_ietf(self):
        spec = self.read("SPEC.md")
        self.assertIn("RESEARCH TOY", spec)
        self.assertIn("NOT an IETF", spec)
        for policy in POLICIES:
            self.assertIn(policy, spec)
        for scenario in SCENARIOS:
            self.assertIn(scenario, spec)

    def test_threat_model_covers_required_attacks(self):
        threat = self.read("THREAT_MODEL.md").lower()
        self.assertIn("research toy", threat)
        self.assertIn("rendezvous prediction", threat)
        self.assertIn("sybil", threat)
        self.assertIn("traffic analysis", threat)
        self.assertIn("bootstrap", threat)
        self.assertIn("discovery", threat)

    def test_why_not_yet_covers_required_reasons(self):
        why = self.read("WHY_NOT_YET.md").lower()
        self.assertIn("research toy", why)
        self.assertIn("discovery", why)
        self.assertIn("abuse", why)
        self.assertIn("years of hardening", why)


if __name__ == "__main__":
    unittest.main()
