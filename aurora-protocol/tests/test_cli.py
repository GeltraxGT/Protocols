"""CLI / bench refusal and argument tests (SPEC.md section 13).

Core-dependent behaviour is skipped when the core simulation is present:
these tests pin the refusal contract (exit 2, nothing fabricated, no
results file written) and the usage contract (exit 1), plus --help (exit 0)
and the executable bit on bin/aurora.
"""

import importlib.util
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
CLI = REPO_ROOT / "bin" / "aurora"
BENCH = REPO_ROOT / "bench" / "bench.py"


def core_present():
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    return importlib.util.find_spec("aurora") is not None


CORE_PRESENT = core_present()


def run_cli(*args):
    return subprocess.run(
        [str(CLI), *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )


class ExecutableAndHelp(unittest.TestCase):
    def test_cli_is_executable(self):
        self.assertTrue(CLI.exists())
        self.assertTrue(os.access(CLI, os.X_OK), "bin/aurora must be executable")

    def test_help_exits_zero_and_lists_subcommands(self):
        result = run_cli("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        for word in ("demo", "bench", "sim"):
            self.assertIn(word, result.stdout)

    def test_subcommand_help_exits_zero(self):
        for sub in ("demo", "bench", "sim"):
            with self.subTest(sub=sub):
                result = run_cli(sub, "--help")
                self.assertEqual(result.returncode, 0, result.stderr)


class UsageErrors(unittest.TestCase):
    """Usage errors exit 1, whether or not the core is present."""

    def test_no_subcommand_exits_one(self):
        result = run_cli()
        self.assertEqual(result.returncode, 1)
        self.assertIn("subcommand", result.stderr)

    def test_unknown_subcommand_exits_one(self):
        result = run_cli("frobnicate")
        self.assertEqual(result.returncode, 1)

    def test_unknown_option_exits_one(self):
        result = run_cli("sim", "--frobnicate")
        self.assertEqual(result.returncode, 1)

    def test_invalid_scenario_exits_one(self):
        result = run_cli("sim", "--scenario", "not_a_scenario")
        self.assertEqual(result.returncode, 1)
        self.assertIn("not_a_scenario", result.stderr)

    def test_negative_seed_exits_one(self):
        result = run_cli("sim", "--seed", "-1")
        self.assertEqual(result.returncode, 1)

    def test_non_integer_seed_exits_one(self):
        result = run_cli("demo", "--seed", "banana")
        self.assertEqual(result.returncode, 1)

    def test_zero_bench_seeds_exits_one(self):
        result = run_cli("bench", "--seeds", "0")
        self.assertEqual(result.returncode, 1)


@unittest.skipIf(CORE_PRESENT, "core present: refusal path not applicable")
class RefusalWithoutCore(unittest.TestCase):
    """Without the core, demo/bench/sim and bench.py refuse with exit 2."""

    def test_demo_refuses(self):
        result = run_cli("demo")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("core", result.stderr.lower())
        self.assertEqual(result.stdout, "")

    def test_sim_refuses(self):
        result = run_cli("sim", "--seed", "3", "--scenario", "cloudy")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("core", result.stderr.lower())
        self.assertEqual(result.stdout, "")

    def test_bench_refuses_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = pathlib.Path(tmp) / "results.json"
            result = run_cli("bench", "--output", str(output))
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("core", result.stderr.lower())
            self.assertFalse(output.exists(), "refusal must not write results")

    def test_bench_script_refuses_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = pathlib.Path(tmp) / "results.json"
            result = subprocess.run(
                [sys.executable, str(BENCH), "--output", str(output)],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("core", result.stderr.lower())
            self.assertFalse(output.exists(), "refusal must not write results")

    def test_bench_script_help_exits_zero(self):
        result = subprocess.run(
            [sys.executable, str(BENCH), "--help"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


class SpecHonesty(unittest.TestCase):
    def test_spec_disclaims_ietf(self):
        spec = (REPO_ROOT / "SPEC.md").read_text(encoding="utf-8")
        self.assertIn("not an IETF RFC", spec)

    def test_no_fabricated_results_committed(self):
        # Before integration there must be no results.json at all, or one
        # clearly marked as a placeholder. Numbers without the core would
        # be fabrication.
        results = REPO_ROOT / "bench" / "results.json"
        if results.exists() and not CORE_PRESENT:
            text = results.read_text(encoding="utf-8").lower()
            self.assertIn("placeholder", text)


if __name__ == "__main__":
    unittest.main()
