"""Slice B tests: docs, bench, CLI.

These tests must pass WITHOUT the prism core present (Slice A may not
be merged yet): refusal paths are exercised by copying bin/prism and
bench/bench.py into a temp tree with no prism/ package. If the core
IS present, demo/sim/bench are additionally exercised for real.
"""
import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "bin" / "prism"
BENCH = ROOT / "bench" / "bench.py"


def core_present():
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    return importlib.util.find_spec("prism") is not None


def run(args, cwd=None, env_extra=None):
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        args, cwd=cwd, env=env, capture_output=True, text=True, timeout=120
    )


class DocsTest(unittest.TestCase):
    def read(self, name):
        path = ROOT / name
        self.assertTrue(path.is_file(), "%s missing" % name)
        return path.read_text(encoding="utf-8")

    def test_docs_exist_with_research_toy_banner(self):
        for name in ("SPEC.md", "THREAT_MODEL.md", "WHY_NOT_YET.md"):
            text = self.read(name)
            self.assertIn("RESEARCH TOY", text, name)
            self.assertGreater(len(text), 2000, name)

    def test_spec_is_explicitly_not_ietf_and_covers_contract(self):
        text = self.read("SPEC.md")
        self.assertIn("not an IETF", text)
        for topic in ("share", "bucket", "rotation", "pseudonym",
                      "reconstruct", "Failure"):
            self.assertIn(topic.lower(), text.lower(), topic)

    def test_threat_model_covers_contract(self):
        text = self.read("THREAT_MODEL.md").lower()
        for topic in ("collud", "proactive", "not implemented",
                      "denial of service", "global", "endpoint",
                      "pitfall", "bucket"):
            self.assertIn(topic, text, topic)

    def test_why_not_yet_covers_contract(self):
        text = self.read("WHY_NOT_YET.md").lower()
        for topic in ("provider cooperation", "latency", "operational",
                      "key management", "standardisation",
                      "signal", "mls", "tls", "mcp"):
            self.assertIn(topic, text, topic)


class CliWithoutCoreTest(unittest.TestCase):
    """Refusal paths: no core -> exit 2, nothing fabricated."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="prism-no-core-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        root = Path(self.tmp)
        (root / "bin").mkdir()
        (root / "bench").mkdir()
        shutil.copy(BIN, root / "bin" / "prism")
        shutil.copy(BENCH, root / "bench" / "bench.py")
        self.bin = str(root / "bin" / "prism")
        self.bench = str(root / "bench" / "bench.py")
        self.results = root / "bench" / "results.json"

    def test_demo_refuses_without_core(self):
        proc = run([sys.executable, self.bin, "demo"], cwd=self.tmp)
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("core", proc.stderr.lower())

    def test_sim_refuses_without_core(self):
        proc = run([sys.executable, self.bin, "sim"], cwd=self.tmp)
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)

    def test_bench_refuses_and_writes_no_file_without_core(self):
        proc = run([sys.executable, self.bench], cwd=self.tmp)
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertFalse(self.results.exists(),
                         "bench fabricated results.json without core")

    def test_cli_bench_refuses_without_core(self):
        proc = run([sys.executable, self.bin, "bench"], cwd=self.tmp)
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertFalse(self.results.exists())


class CliUsageTest(unittest.TestCase):
    def test_bin_prism_exists_and_is_executable(self):
        self.assertTrue(BIN.is_file())
        mode = BIN.stat().st_mode
        self.assertTrue(mode & stat.S_IXUSR, "bin/prism lacks exec bit")

    def test_no_args_is_usage_error(self):
        proc = run([sys.executable, str(BIN)], cwd=str(ROOT))
        self.assertEqual(proc.returncode, 1)

    def test_unknown_command_is_usage_error(self):
        proc = run([sys.executable, str(BIN), "frobnicate"], cwd=str(ROOT))
        self.assertEqual(proc.returncode, 1)

    def test_help_exits_zero(self):
        proc = run([sys.executable, str(BIN), "--help"], cwd=str(ROOT))
        self.assertEqual(proc.returncode, 0)
        self.assertIn("demo", proc.stdout)


@unittest.skipUnless(core_present(), "prism core (Slice A) not present")
class WithCoreTest(unittest.TestCase):
    def test_demo_round_trip_and_k_minus_1_failure(self):
        proc = run([sys.executable, str(BIN), "demo"], cwd=str(ROOT))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("round-trip OK", proc.stdout)
        self.assertIn("k-1", proc.stdout)
        self.assertIn("failed to reconstruct", proc.stdout)

    def test_sim_prints_table(self):
        proc = run([sys.executable, str(BIN), "sim"], cwd=str(ROOT))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        for token in ("prism", "prism_wide", "single_e2e", "replicated",
                      "clean", "colluding_k"):
            self.assertIn(token, proc.stdout)

    def test_bench_writes_averaged_results_and_overhead(self):
        # Run a copy of bench.py in a temp tree (core via PYTHONPATH)
        # so the test does not depend on / overwrite repo results.
        tmp = tempfile.mkdtemp(prefix="prism-bench-")
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        bench_dir = Path(tmp) / "bench"
        bench_dir.mkdir()
        shutil.copy(BENCH, bench_dir / "bench.py")
        proc = run([sys.executable, str(bench_dir / "bench.py")], cwd=tmp,
                   env_extra={"PYTHONPATH": str(ROOT)})
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        payload = json.loads((bench_dir / "results.json").read_text())
        self.assertEqual(payload["seeds"], [42, 43, 44, 45, 46])
        self.assertEqual(len(payload["results"]),
                         len(payload["policies"]) * len(payload["scenarios"]))
        for entry in payload["results"]:
            for key in ("reconstruction_rate", "compromise_rate",
                        "overhead_ratio", "mean_latency_ticks",
                        "metadata_exposure"):
                self.assertIn(key, entry)
        sizes = {row["message_bytes"] for row in payload["overhead"]}
        self.assertEqual(sizes, {32, 200, 2000})


if __name__ == "__main__":
    unittest.main()
