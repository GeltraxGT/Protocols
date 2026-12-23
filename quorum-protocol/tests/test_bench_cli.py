"""Slice B tests: docs, bench refusal paths, CLI shape.

Tolerant of simulation-core absence: slices land independently, so where
the core (quorum package) is missing these tests assert the refusal path
(exit 2, nothing fabricated) instead of skipping everything.
"""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CLI = REPO / "bin" / "quorum"
BENCH = REPO / "bench" / "bench.py"

sys.path.insert(0, str(REPO))
try:
    import quorum.sim  # noqa: F401

    CORE_PRESENT = True
except ImportError:
    CORE_PRESENT = False


def run(args):
    return subprocess.run(
        [sys.executable, *args],
        capture_output=True,
        text=True,
        cwd=str(REPO),
        timeout=60,
    )


class DocsTest(unittest.TestCase):
    def test_docs_exist_with_research_toy_banner(self):
        for name in ("SPEC.md", "THREAT_MODEL.md", "WHY_NOT_YET.md"):
            path = REPO / name
            self.assertTrue(path.is_file(), f"{name} missing")
            text = path.read_text(encoding="utf-8")
            self.assertIn("RESEARCH TOY", text, name)
            self.assertIn("do not use in production", text.lower(), name)
            self.assertGreater(len(text), 3000, f"{name} suspiciously short")

    def test_spec_is_explicitly_not_ietf_and_covers_concepts(self):
        text = (REPO / "SPEC.md").read_text(encoding="utf-8").lower()
        self.assertIn("not", text)
        self.assertIn("ietf", text)
        for term in (
            "distributed key generation",
            "threshold",
            "revocation",
            "rotation",
            "proactive refresh",
            "expiry",
            "no security claim",
        ):
            self.assertIn(term, text)

    def test_threat_model_covers_required_threats(self):
        text = (REPO / "THREAT_MODEL.md").read_text(encoding="utf-8").lower()
        for term in (
            "collusion",
            "coercion",
            "lost",
            "availability cliff",
            "liveness",
            "theft accumulation",
            "dealer",
            "metadata",
            "recovery",
        ):
            self.assertIn(term, text)

    def test_why_not_yet_compares_alternatives(self):
        text = (REPO / "WHY_NOT_YET.md").read_text(encoding="utf-8").lower()
        for term in (
            "ux",
            "recovery paradox",
            "standardisation",
            "latency",
            "single-key",
            "multisig",
            "passkey",
            "webauthn",
            "mcp",
        ):
            self.assertIn(term, text)


class CliShapeTest(unittest.TestCase):
    def test_help(self):
        for args in (["--help"], ["-h"], ["help"]):
            result = run([str(CLI), *args])
            self.assertEqual(result.returncode, 0, args)
            for word in ("demo", "bench", "sim", "RESEARCH TOY"):
                self.assertIn(word, result.stdout)

    def test_no_args_and_unknown_command_are_usage_errors(self):
        self.assertEqual(run([str(CLI)]).returncode, 1)
        self.assertEqual(run([str(CLI), "frobnicate"]).returncode, 1)

    def test_sim_rejects_unknown_scenario_before_core_check(self):
        result = run([str(CLI), "sim", "not_a_scenario"])
        self.assertEqual(result.returncode, 1)
        self.assertIn("unknown scenario", result.stderr)

    def test_bench_rejects_unknown_option(self):
        self.assertEqual(run([str(CLI), "bench", "--nope"]).returncode, 1)

    @unittest.skipUnless(
        os.access(CLI, os.X_OK),
        "exec bit not present (API push may drop it; coordinator fixes)",
    )
    def test_cli_is_executable(self):
        self.assertTrue(os.access(CLI, os.X_OK))


class RefusalOrCoreTest(unittest.TestCase):
    def test_bench_script(self):
        result = run([str(BENCH)])
        if CORE_PRESENT:
            self.assertEqual(result.returncode, 0, result.stderr)
            json.loads(result.stdout)  # must be real JSON, not prose
        else:
            self.assertEqual(result.returncode, 2)
            self.assertIn("refusing to fabricate", result.stderr)
            self.assertEqual(result.stdout.strip(), "")

    def test_bench_script_help(self):
        result = run([str(BENCH), "--help"])
        self.assertEqual(result.returncode, 0)
        self.assertIn("--write", result.stdout)

    def test_cli_bench(self):
        result = run([str(CLI), "bench"])
        if CORE_PRESENT:
            self.assertEqual(result.returncode, 0, result.stderr)
            json.loads(result.stdout)
        else:
            self.assertEqual(result.returncode, 2)
            self.assertIn("refusing", result.stderr)

    def test_cli_demo(self):
        result = run([str(CLI), "demo"])
        self.assertIn("RESEARCH TOY", result.stdout)
        if CORE_PRESENT:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertEqual(result.returncode, 2)
            self.assertIn("refusing", result.stderr)

    def test_cli_sim_default_and_named(self):
        for args in (["sim"], ["sim", "normal"], ["sim", "coercion"]):
            result = run([str(CLI), *args])
            if CORE_PRESENT:
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("scenario:", result.stdout)
                self.assertIn("quorum-2-of-3", result.stdout)
            else:
                self.assertEqual(result.returncode, 2, args)
                self.assertIn("refusing", result.stderr)


if __name__ == "__main__":
    unittest.main()
