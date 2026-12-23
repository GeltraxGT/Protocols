"""Slice B tests: SPEC, bench refusal, and the bin/abacus CLI.

Core-absent paths are tested in an isolated copy of bin/ + bench/ with no
abacus package beside them, so they pass whether or not Slice A has
landed. Core-present paths run only when the core is importable.
"""
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
CLI = ROOT / "bin" / "abacus"
BENCH = ROOT / "bench" / "bench.py"
CORE_PRESENT = importlib.util.find_spec("abacus") is not None


def run(argv, cwd=ROOT):
    return subprocess.run([str(a) for a in argv], cwd=cwd,
                          capture_output=True, text=True, timeout=60)


class IsolatedLayout:
    """Copy bin/abacus + bench/bench.py into a temp root with no core."""

    def __enter__(self):
        self.tmp = tempfile.mkdtemp(prefix="abacus-no-core-")
        root = pathlib.Path(self.tmp)
        (root / "bin").mkdir()
        (root / "bench").mkdir()
        shutil.copy2(CLI, root / "bin" / "abacus")
        shutil.copy2(BENCH, root / "bench" / "bench.py")
        self.root = root
        return root

    def __exit__(self, *exc):
        shutil.rmtree(self.tmp, ignore_errors=True)


class SpecAndFiles(unittest.TestCase):
    def test_spec_exists_and_disclaims_ietf(self):
        spec = (ROOT / "SPEC.md").read_text()
        self.assertIn("not an IETF", spec)
        for topic in ("soroban", "suanpan", "carry", "check()",
                      "slip", "misread", "carry omission",
                      "run_benchmark", "Honest limits"):
            self.assertIn(topic, spec, topic)

    def test_cli_exists_and_is_executable(self):
        self.assertTrue(CLI.exists())
        self.assertTrue(os.access(CLI, os.X_OK), "bin/abacus not executable")

    def test_bench_exists(self):
        self.assertTrue(BENCH.exists())


class Usage(unittest.TestCase):
    def test_help_exits_0(self):
        result = run([CLI, "--help"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("demo", result.stdout)

    def test_no_args_exits_1(self):
        self.assertEqual(run([CLI]).returncode, 1)

    def test_unknown_command_exits_1(self):
        self.assertEqual(run([CLI, "frobnicate"]).returncode, 1)

    def test_sim_rejects_unknown_policy(self):
        self.assertEqual(run([CLI, "sim", "quantum"]).returncode, 1)

    def test_sim_rejects_unknown_scenario(self):
        self.assertEqual(
            run([CLI, "sim", "soroban", "nope"]).returncode, 1)

    def test_sim_rejects_non_integer_seed(self):
        self.assertEqual(
            run([CLI, "sim", "soroban", "audit", "abc"]).returncode, 1)


class CoreAbsentRefusal(unittest.TestCase):
    """Exit 2, clear message, and no fabricated output files."""

    def test_demo_refuses_without_core(self):
        with IsolatedLayout() as root:
            result = run([root / "bin" / "abacus", "demo"], cwd=root)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("refusing", result.stderr)

    def test_sim_refuses_without_core(self):
        with IsolatedLayout() as root:
            result = run([root / "bin" / "abacus", "sim"], cwd=root)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("refusing", result.stderr)

    def test_bench_command_refuses_without_core(self):
        with IsolatedLayout() as root:
            result = run([root / "bin" / "abacus", "bench"], cwd=root)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertFalse((root / "bench" / "results.json").exists())

    def test_bench_script_refuses_without_core(self):
        with IsolatedLayout() as root:
            result = run([sys.executable, root / "bench" / "bench.py"],
                         cwd=root)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("refusing", result.stderr)
            self.assertFalse((root / "bench" / "results.json").exists())


@unittest.skipUnless(CORE_PRESENT, "core (Slice A) not present")
class CorePresent(unittest.TestCase):
    def test_demo_exits_0(self):
        result = run([CLI, "demo"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("soroban", result.stdout)

    def test_sim_exits_0_with_json(self):
        result = run([CLI, "sim", "suanpan", "noisy_operator", "42"])
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["policy"], "suanpan")
        self.assertIn("metrics", payload)

    def test_bench_writes_results_in_isolated_copy(self):
        with IsolatedLayout() as root:
            shutil.copytree(ROOT / "abacus", root / "abacus",
                            ignore=shutil.ignore_patterns("__pycache__"))
            result = run([root / "bin" / "abacus", "bench"], cwd=root)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(
                (root / "bench" / "results.json").read_text())
            self.assertTrue({"policies", "scenarios", "results"}
                            <= set(data))


if __name__ == "__main__":
    unittest.main()
