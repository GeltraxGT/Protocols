"""Slice B tests: docs banners, bench refusal/success, CLI exit codes.

Refusal is tested with MIRAGE_FORCE_NO_CORE=1 so it stays covered after
Slice A lands the real core. Success paths use a fake core in a temp
copy of bench/+bin/, never fabricated numbers in the repo itself.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAKE_CORE = '''
def run_simulation(policy, scenario, seed=42, ticks=200):
    return {
        "overhead_ratio": 1.0 if policy == "plain" else 2.5,
        "decoy_believability": 0.0 if policy == "plain" else 0.4,
        "detection_probability": 0.0 if policy == "plain" else 0.6,
        "metadata_leak": 0.5,
        "maintenance_cost": 0 if policy == "plain" else 17,
        "usability_cost": 0.1,
        "real_delivered": True,
        "decoy_presented": policy != "plain",
        "seed_echo": seed,
        "ticks_echo": ticks,
    }
'''


def run(cmd, cwd=ROOT, env_extra=None):
    env = dict(os.environ)
    env.pop("MIRAGE_FORCE_NO_CORE", None)
    if env_extra:
        env.update(env_extra)
    return subprocess.run(cmd, cwd=cwd, env=env,
                          capture_output=True, text=True, timeout=60)


class DocsTest(unittest.TestCase):
    def test_docs_exist_with_banner_and_limits(self):
        for name in ("SPEC.md", "THREAT_MODEL.md", "WHY_NOT_YET.md"):
            with open(os.path.join(ROOT, name), encoding="utf-8") as fh:
                text = fh.read()
            self.assertIn("RESEARCH TOY", text, name)
            self.assertIn("NOT A SECURITY PRODUCT", text, name)
            self.assertIn("evade law", text, name)

    def test_spec_is_explicitly_not_ietf(self):
        with open(os.path.join(ROOT, "SPEC.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("NOT IETF", text)
        self.assertIn("not cryptography", text.lower())

    def test_threat_model_covers_required_topics(self):
        with open(os.path.join(ROOT, "THREAT_MODEL.md"), encoding="utf-8") as fh:
            text = fh.read().lower()
        for topic in ("coercion", "forensic", "decoy detection",
                      "metadata", "behaviour", "legal", "social"):
            self.assertIn(topic, text)

    def test_why_not_yet_covers_required_topics(self):
        with open(os.path.join(ROOT, "WHY_NOT_YET.md"), encoding="utf-8") as fh:
            text = fh.read().lower()
        for topic in ("usability", "believability decay", "metadata",
                      "legal", "social", "years of research"):
            self.assertIn(topic, text)


class RefusalTest(unittest.TestCase):
    """Without the core, bench and CLI refuse (exit 2), never fabricate."""

    env = {"MIRAGE_FORCE_NO_CORE": "1"}

    def test_bench_refuses_exit_2_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "results.json")
            proc = run([sys.executable, "bench/bench.py", "--out", out],
                       env_extra=self.env)
            self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
            self.assertIn("refusing to fabricate", proc.stderr)
            self.assertFalse(os.path.exists(out))

    def test_cli_demo_bench_sim_refuse_exit_2(self):
        for cmd in (["demo"], ["bench"], ["sim"],
                    ["sim", "--policy", "deniable_mirage",
                     "--scenario", "forensic"]):
            proc = run([sys.executable, "bin/mirage"] + cmd,
                       env_extra=self.env)
            self.assertEqual(proc.returncode, 2,
                             f"{cmd}: {proc.stdout}{proc.stderr}")
            self.assertIn("RESEARCH TOY", proc.stdout)


class CliUsageTest(unittest.TestCase):
    def test_help_exit_0(self):
        for cmd in (["--help"], ["help"], ["sim", "--help"]):
            proc = run([sys.executable, "bin/mirage"] + cmd)
            self.assertEqual(proc.returncode, 0, cmd)

    def test_no_args_and_unknown_exit_1(self):
        for cmd in ([], ["bogus"], ["sim", "--policy", "nope"],
                    ["sim", "--scenario", "nope"],
                    ["sim", "--seed", "abc"], ["sim", "--ticks", "0"],
                    ["demo", "--bogus", "x"], ["bench", "--policy", "plain"]):
            proc = run([sys.executable, "bin/mirage"] + cmd)
            self.assertEqual(proc.returncode, 1,
                             f"{cmd}: rc={proc.returncode} {proc.stderr}")

    def test_bench_usage_error_exit_1_not_2(self):
        proc = run([sys.executable, "bench/bench.py", "--bogus"])
        self.assertEqual(proc.returncode, 1)

    def test_cli_is_executable(self):
        self.assertTrue(os.access(os.path.join(ROOT, "bin", "mirage"),
                                  os.X_OK))


class FakeCoreSuccessTest(unittest.TestCase):
    """With a core present, bench writes results and CLI exits 0."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        for sub in ("bench", "bin", "mirage"):
            os.makedirs(os.path.join(self.tmp, sub))
        shutil.copy(os.path.join(ROOT, "bench", "bench.py"),
                    os.path.join(self.tmp, "bench", "bench.py"))
        shutil.copy(os.path.join(ROOT, "bin", "mirage"),
                    os.path.join(self.tmp, "bin", "mirage"))
        with open(os.path.join(self.tmp, "mirage", "__init__.py"),
                  "w", encoding="utf-8") as fh:
            fh.write(FAKE_CORE)

    def test_bench_writes_full_matrix(self):
        proc = run([sys.executable, "bench/bench.py",
                    "--seed", "7", "--ticks", "50"], cwd=self.tmp)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        with open(os.path.join(self.tmp, "bench", "results.json"),
                  encoding="utf-8") as fh:
            payload = json.load(fh)
        self.assertIn("RESEARCH TOY", payload["banner"])
        self.assertEqual(payload["seed"], 7)
        self.assertEqual(len(payload["results"]), 15)  # 3 policies x 5
        for row in payload["results"]:
            self.assertEqual(row["missing_expected_metrics"], [])
            self.assertEqual(row["metrics"]["seed_echo"], 7)
            self.assertEqual(row["metrics"]["ticks_echo"], 50)

    def test_cli_demo_sim_bench_exit_0(self):
        demo = run([sys.executable, "bin/mirage", "demo"], cwd=self.tmp)
        self.assertEqual(demo.returncode, 0, demo.stdout + demo.stderr)
        for policy in ("plain", "deniable", "deniable_mirage"):
            self.assertIn(policy, demo.stdout)
        sim = run([sys.executable, "bin/mirage", "sim",
                   "--policy", "plain", "--scenario", "casual"],
                  cwd=self.tmp)
        self.assertEqual(sim.returncode, 0, sim.stdout + sim.stderr)
        self.assertIn('"overhead_ratio": 1.0', sim.stdout)
        bench = run([sys.executable, "bin/mirage", "bench"], cwd=self.tmp)
        self.assertEqual(bench.returncode, 0, bench.stdout + bench.stderr)
        self.assertTrue(os.path.isfile(
            os.path.join(self.tmp, "bench", "results.json")))


if __name__ == "__main__":
    unittest.main()
