"""Tests for bin/typewriter, bench/bench.py, and SPEC.md honesty rules.

Refusal paths are tested in a temporary copy of bin/ + bench/ with no
`typewriter` core package, so they pass whether or not Slice A (the core)
has landed in this checkout. Core-dependent tests run against the real
checkout and skip cleanly when the core is absent.
"""

import json
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "bin" / "typewriter"
BENCH = ROOT / "bench" / "bench.py"
CORE_PRESENT = (ROOT / "typewriter").exists()

POLICIES = ["qwerty", "dvorak", "colemak", "alphabetical"]
SCENARIOS = ["slow", "office", "fast", "burst", "long_document", "worn_ribbon"]


def run(argv, cwd=None):
    return subprocess.run(
        [sys.executable, *argv],
        capture_output=True,
        text=True,
        cwd=cwd,
        timeout=120,
    )


class CorelessCopyMixin:
    """A temp repo skeleton with bin/ + bench/ but deliberately no core."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name)
        (root / "bin").mkdir()
        (root / "bench").mkdir()
        shutil.copy(CLI, root / "bin" / "typewriter")
        shutil.copy(BENCH, root / "bench" / "bench.py")
        self.cli = root / "bin" / "typewriter"
        self.bench = root / "bench" / "bench.py"
        self.results = root / "bench" / "results.json"
        self.assertFalse((root / "typewriter").exists())


class RefusalWithoutCoreTest(CorelessCopyMixin, unittest.TestCase):
    def test_demo_refuses_cleanly(self):
        proc = run([str(self.cli), "demo"])
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn("core", proc.stderr.lower())
        self.assertNotIn("qwerty", proc.stdout)  # no fabricated table

    def test_sim_refuses_cleanly(self):
        proc = run(
            [str(self.cli), "sim", "--policy", "dvorak",
             "--scenario", "fast", "--seed", "7"]
        )
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn("core", proc.stderr.lower())
        self.assertEqual(proc.stdout.strip(), "")  # no fabricated JSON

    def test_bench_subcommand_refuses_and_writes_nothing(self):
        proc = run([str(self.cli), "bench"])
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertFalse(self.results.exists())

    def test_bench_script_refuses_and_writes_nothing(self):
        proc = run([str(self.bench)])
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn("core", proc.stderr.lower())
        self.assertFalse(self.results.exists())


class UsageTest(unittest.TestCase):
    def test_no_subcommand_is_usage_error(self):
        proc = run([str(CLI)])
        self.assertEqual(proc.returncode, 2)

    def test_unknown_subcommand_is_usage_error(self):
        proc = run([str(CLI), "frobnicate"])
        self.assertEqual(proc.returncode, 2)

    def test_invalid_policy_is_usage_error(self):
        proc = run([str(CLI), "sim", "--policy", "azerty"])
        self.assertEqual(proc.returncode, 2)

    def test_invalid_scenario_is_usage_error(self):
        proc = run([str(CLI), "sim", "--scenario", "telepathic"])
        self.assertEqual(proc.returncode, 2)

    def test_non_integer_seed_is_usage_error(self):
        proc = run([str(CLI), "sim", "--seed", "banana"])
        self.assertEqual(proc.returncode, 2)

    def test_help_succeeds(self):
        proc = run([str(CLI), "--help"])
        self.assertEqual(proc.returncode, 0)
        for word in ("demo", "bench", "sim"):
            self.assertIn(word, proc.stdout)


class ExecutableBitTest(unittest.TestCase):
    def test_cli_and_bench_are_executable(self):
        for path in (CLI, BENCH):
            mode = path.stat().st_mode
            self.assertTrue(
                mode & stat.S_IXUSR, f"{path} is not executable (mode {oct(mode)})"
            )


class SpecHonestyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = (ROOT / "SPEC.md").read_text()

    def test_spec_says_not_ietf(self):
        self.assertIn("NOT an IETF", self.spec)

    def test_qwerty_history_contested(self):
        lowered = self.spec.lower()
        self.assertIn("contested", lowered)
        self.assertIn("anti-jam", lowered)
        self.assertIn("telegraph", lowered)
        self.assertIn("remington", lowered)

    def test_spec_covers_mechanics_and_gaming(self):
        lowered = self.spec.lower()
        for topic in ("jam", "ribbon", "carriage", "gaming", "honest limits"):
            self.assertIn(topic, lowered)


@unittest.skipUnless(CORE_PRESENT, "simulation core (Slice A) not present")
class WithCoreTest(unittest.TestCase):
    def test_sim_prints_json_metrics(self):
        proc = run(
            [str(CLI), "sim", "--policy", "colemak",
             "--scenario", "burst", "--seed", "7"]
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["policy"], "colemak")
        self.assertEqual(result["scenario"], "burst")
        self.assertEqual(result["seed"], 7)
        for field in ("chars_attempted", "chars_completed", "jams",
                      "jam_rate_per_1000", "nominal_wpm", "effective_wpm",
                      "total_time_s", "carriage_returns", "ribbon_reversals",
                      "ribbon_replacements", "faded_chars", "ink_remaining"):
            self.assertIn(field, result)

    def test_sim_defaults(self):
        proc = run([str(CLI), "sim"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["policy"], "qwerty")
        self.assertEqual(result["scenario"], "office")
        self.assertEqual(result["seed"], 42)

    def test_demo_prints_table_with_all_layouts(self):
        proc = run([str(CLI), "demo"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for policy in POLICIES:
            self.assertIn(policy, proc.stdout)

    def test_bench_writes_full_grid(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "results.json"
            proc = run([str(BENCH), "--seeds", "42", "--output", str(output)])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            payload = json.loads(output.read_text())
            self.assertEqual(payload["policies"], POLICIES)
            self.assertEqual(payload["scenarios"], SCENARIOS)
            self.assertEqual(payload["seeds"], [42])
            cells = {
                (r["policy"], r["scenario"], r["seed"])
                for r in payload["results"]
            }
            expected = {
                (p, s, 42) for p in POLICIES for s in SCENARIOS
            }
            self.assertEqual(cells, expected)
            self.assertEqual(len(payload["results"]), len(expected))


if __name__ == "__main__":
    unittest.main()
