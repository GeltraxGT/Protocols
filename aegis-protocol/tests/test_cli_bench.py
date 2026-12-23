"""Slice B tests: docs banners/labelling, CLI exit codes, bench refusal.

Must pass with or without aegis.core (slice A): refusal paths are forced via
AEGIS_FORCE_NO_CORE=1, and success paths use a fake core in a temp dir via
AEGIS_CORE_PATH. No aegis/ package is created in the repo.
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def run(args, env_extra=None):
    env = dict(os.environ)
    env.pop("AEGIS_FORCE_NO_CORE", None)
    env.pop("AEGIS_CORE_PATH", None)
    if env_extra:
        env.update(env_extra)
    return subprocess.run(args, cwd=ROOT, env=env,
                          capture_output=True, text=True, timeout=60)


def make_fake_core(tmp):
    pkg = pathlib.Path(tmp) / "aegis"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("")
    (pkg / "core.py").write_text(
        "def negotiate(client_suites, server_suites, policy):\n"
        "    mutual = [s for s in client_suites if s in server_suites]\n"
        "    if policy == 'pq_required' and not any(\n"
        "            'hybrid' in s or 'pq' in s for s in mutual):\n"
        "        return {'chosen': None, 'reason': 'below pq_required floor'}\n"
        "    return {'chosen': mutual[0] if mutual else None,\n"
        "            'reason': 'mutual suite' if mutual else 'no mutual suite'}\n"
        "\n"
        "def run_benchmark(seed=42):\n"
        "    return {'seed': seed,\n"
        "            'suites': {'tls13-x25519': {'handshake_bytes': 128},\n"
        "                       'aegis-hybrid-768': {'handshake_bytes': 2400}},\n"
        "            'attacks': {'downgrade_detected': 10,\n"
        "                        'downgrade_ablation_succeeded': 10}}\n"
    )
    return {"AEGIS_CORE_PATH": tmp}


class Docs(unittest.TestCase):
    def test_banner_and_modelled_labelling(self):
        for name in ("SPEC.md", "THREAT_MODEL.md", "WHY_NOT_YET.md"):
            text = (ROOT / name).read_text()
            self.assertIn("RESEARCH TOY", text, name)
            self.assertIn("modelled", text.lower(), name)
            self.assertIn("Not cryptography", text, name)

    def test_spec_not_ietf_and_suite_table(self):
        text = (ROOT / "SPEC.md").read_text()
        self.assertIn("not an IETF", text)
        for suite in ("tls13-x25519", "aegis-hybrid-768", "aegis-hybrid-1024",
                      "aegis-pq-only-768", "aegis-legacy-rsa"):
            self.assertIn(suite, text)
        for figure in ("1184", "1088", "1568", "3309", "32 B"):
            self.assertIn(figure, text)
        for topic in ("negotiat", "transcript", "rotation", "policy floor",
                      "combiner"):
            self.assertIn(topic, text.lower())

    def test_threat_model_topics(self):
        text = (ROOT / "THREAT_MODEL.md").read_text().lower()
        for topic in ("downgrade", "harvest-now-decrypt-later", "side channel",
                      "suite stripping", "epoch skew", "middlebox",
                      "algorithm breakage", "does not solve"):
            self.assertIn(topic, text)

    def test_why_not_yet_topics(self):
        text = (ROOT / "WHY_NOT_YET.md").read_text()
        for topic in ("FIPS 203", "FIPS 204", "fragmentation", "ossification",
                      "HSM", "agility", "migration"):
            self.assertIn(topic.lower(), text.lower())
        # No fabricated citations: no URLs in the doc.
        self.assertNotIn("http://", text)
        self.assertNotIn("https://", text)


class CliRefusalWithoutCore(unittest.TestCase):
    env = {"AEGIS_FORCE_NO_CORE": "1"}

    def test_each_command_refuses_exit2(self):
        for cmd in ("demo", "bench", "sim"):
            r = run([sys.executable, "bin/aegis", cmd], self.env)
            self.assertEqual(r.returncode, 2, (cmd, r.stdout, r.stderr))
            self.assertIn("refusing", r.stderr.lower())

    def test_bench_script_refuses_exit2_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "results.json"
            r = run([sys.executable, "bench/bench.py",
                     "--output", str(out)], self.env)
            self.assertEqual(r.returncode, 2, (r.stdout, r.stderr))
            self.assertIn("refusing", r.stderr.lower())
            self.assertFalse(out.exists())

    def test_usage_errors_exit1(self):
        for args in ([], ["bogus"], ["demo", "extra"]):
            r = run([sys.executable, "bin/aegis", *args], self.env)
            self.assertEqual(r.returncode, 1, (args, r.stdout, r.stderr))


class CliWithFakeCore(unittest.TestCase):
    def test_demo_sim_bench_exit0(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = make_fake_core(tmp)
            demo = run([sys.executable, "bin/aegis", "demo"], env)
            self.assertEqual(demo.returncode, 0, demo.stderr)
            self.assertIn("RESEARCH TOY", demo.stdout)
            self.assertIn("aegis-hybrid-768", demo.stdout)
            self.assertIn("pq_required", demo.stdout)

            sim = run([sys.executable, "bin/aegis", "sim"], env)
            self.assertEqual(sim.returncode, 0, sim.stderr)
            self.assertIn("downgrade_detected", sim.stdout)

            out = pathlib.Path(tmp) / "results.json"
            bench = run([sys.executable, "bin/aegis", "bench",
                         "--seed", "7", "--output", str(out)], env)
            self.assertEqual(bench.returncode, 0, bench.stderr)
            data = json.loads(out.read_text())
            self.assertEqual(data["seed"], 7)
            self.assertGreater(
                data["suites"]["aegis-hybrid-768"]["handshake_bytes"],
                data["suites"]["tls13-x25519"]["handshake_bytes"])

    def test_bench_script_writes_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = make_fake_core(tmp)
            out = pathlib.Path(tmp) / "nested" / "results.json"
            r = run([sys.executable, "bench/bench.py", "--seed", "3",
                     "--output", str(out)], env)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(out.read_text())["seed"], 3)


class Layout(unittest.TestCase):
    def test_bin_aegis_executable_and_core_package_present(self):
        # Integration: slice A's aegis/ core is merged, so the slice-B
        # "must not create the package" guard no longer applies.
        self.assertTrue(os.access(ROOT / "bin" / "aegis", os.X_OK))
        self.assertTrue((ROOT / "aegis" / "core.py").exists(),
                        "integrated core package should be present")


if __name__ == "__main__":
    unittest.main()
