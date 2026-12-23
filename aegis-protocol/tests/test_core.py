import json
import unittest

from aegis import (
    SUITES,
    hndl_risk,
    negotiate,
    negotiate_epochs,
    run_benchmark,
    simulate_downgrade,
    suite_for_epoch,
    transcript_hash,
    verify_transcript,
)

ALL = list(SUITES)
CLIENT = ["aegis-hybrid-1024", "aegis-hybrid-768", "tls13-x25519", "aegis-legacy-rsa"]


class Registry(unittest.TestCase):
    def test_suites_present(self):
        for name in ("tls13-x25519", "aegis-hybrid-768", "aegis-hybrid-1024",
                     "aegis-pq-only-768", "aegis-legacy-rsa"):
            self.assertIn(name, SUITES)

    def test_modelled_figures(self):
        # Public known figures, modelled: X25519 32; ML-KEM-768 ek 1184/ct 1088;
        # ML-KEM-1024 1568/1568; ML-DSA-65 sig 3309/pk 1952; Ed25519 sig 64.
        self.assertEqual(SUITES["tls13-x25519"].client_keyshare_bytes, 32)
        self.assertEqual(SUITES["tls13-x25519"].signature_bytes, 64)
        h768 = SUITES["aegis-hybrid-768"]
        self.assertEqual(h768.client_keyshare_bytes, 32 + 1184)
        self.assertEqual(h768.server_keyshare_bytes, 32 + 1088)
        self.assertEqual(h768.signature_bytes, 3309)
        self.assertEqual(h768.public_key_bytes, 1952)
        h1024 = SUITES["aegis-hybrid-1024"]
        self.assertEqual(h1024.client_keyshare_bytes, 32 + 1568)
        self.assertEqual(h1024.server_keyshare_bytes, 32 + 1568)
        self.assertEqual(SUITES["aegis-pq-only-768"].client_keyshare_bytes, 1184)
        self.assertEqual(SUITES["aegis-pq-only-768"].server_keyshare_bytes, 1088)

    def test_quantum_flags_and_hybrid_shape(self):
        self.assertFalse(SUITES["tls13-x25519"].quantum_resistant)
        self.assertFalse(SUITES["aegis-legacy-rsa"].quantum_resistant)
        for name in ("aegis-hybrid-768", "aegis-hybrid-1024", "aegis-pq-only-768"):
            self.assertTrue(SUITES[name].quantum_resistant, name)
        self.assertTrue(SUITES["aegis-hybrid-768"].hybrid)
        self.assertTrue(SUITES["aegis-pq-only-768"].pq_only)

    def test_hybrid_bytes_exceed_classical_honest_cost(self):
        base = SUITES["tls13-x25519"].handshake_bytes
        for name in ("aegis-hybrid-768", "aegis-hybrid-1024", "aegis-pq-only-768"):
            self.assertGreater(SUITES[name].handshake_bytes, base, name)
        self.assertGreater(SUITES["aegis-hybrid-1024"].handshake_bytes,
                           SUITES["aegis-hybrid-768"].handshake_bytes)


class Negotiate(unittest.TestCase):
    def test_prefer_strongest_picks_hybrid_1024(self):
        r = negotiate(CLIENT, ALL, "prefer_strongest")
        self.assertTrue(r.ok)
        self.assertEqual(r.suite, "aegis-hybrid-1024")

    def test_prefer_hybrid_refuses_classical_only(self):
        r = negotiate(["tls13-x25519"], ALL, "prefer_hybrid")
        self.assertFalse(r.ok)
        self.assertIsNone(r.suite)
        self.assertIn("floor", r.reason)

    def test_prefer_hybrid_refuses_pq_only(self):
        r = negotiate(["aegis-pq-only-768"], ALL, "prefer_hybrid")
        self.assertFalse(r.ok)

    def test_pq_required_accepts_pq_only_refuses_classical(self):
        self.assertEqual(negotiate(["aegis-pq-only-768"], ALL, "pq_required").suite,
                         "aegis-pq-only-768")
        r = negotiate(["tls13-x25519", "aegis-legacy-rsa"], ALL, "pq_required")
        self.assertFalse(r.ok)
        self.assertIn("quantum-resistant", r.reason)

    def test_prefer_strongest_floor_refuses_legacy_only(self):
        r = negotiate(["aegis-legacy-rsa"], ALL, "prefer_strongest")
        self.assertFalse(r.ok)
        self.assertIn("floor", r.reason)

    def test_interop_allows_classical_and_legacy_with_note(self):
        self.assertEqual(negotiate(["tls13-x25519"], ALL, "interop").suite,
                         "tls13-x25519")
        r = negotiate(["aegis-legacy-rsa"], ALL, "interop")
        self.assertTrue(r.ok)
        self.assertIn("legacy", r.reason)

    def test_no_common_and_unknown_suite_refuse_with_reason(self):
        r = negotiate(["tls13-x25519"], ["aegis-hybrid-768"], "interop")
        self.assertFalse(r.ok)
        self.assertIn("no suite in common", r.reason)
        r = negotiate(["nope"], ALL, "interop")
        self.assertFalse(r.ok)
        self.assertIn("unknown suite", r.reason)

    def test_unknown_policy_raises(self):
        with self.assertRaises(ValueError):
            negotiate(CLIENT, ALL, "yolo")

    def test_never_below_floor(self):
        for policy in ("prefer_strongest", "prefer_hybrid", "pq_required"):
            r = negotiate(["aegis-legacy-rsa"], ALL, policy)
            self.assertFalse(r.ok, policy)


class Transcript(unittest.TestCase):
    def test_same_view_verifies(self):
        view = [{"type": "ClientHello", "suites": CLIENT}, "ServerHello"]
        self.assertTrue(verify_transcript(view, list(view)))

    def test_tamper_detected(self):
        client = [{"type": "ClientHello", "suites": CLIENT}]
        server = [{"type": "ClientHello", "suites": ["aegis-legacy-rsa"]}]
        self.assertFalse(verify_transcript(client, server))

    def test_boundaries_and_key_order(self):
        self.assertNotEqual(transcript_hash(["ab", "c"]), transcript_hash(["a", "bc"]))
        self.assertEqual(transcript_hash([{"a": 1, "b": 2}]),
                         transcript_hash([{"b": 2, "a": 1}]))
        self.assertEqual(len(transcript_hash(["x"])), 64)


class Downgrade(unittest.TestCase):
    def test_detected_with_binding(self):
        r = simulate_downgrade(CLIENT, ALL, "interop", transcript_binding=True)
        self.assertTrue(r.detected)
        self.assertTrue(r.refused)
        self.assertFalse(r.succeeded)
        self.assertIsNone(r.chosen_suite)
        self.assertEqual(r.original_suite, "aegis-hybrid-1024")
        self.assertEqual(r.attempted_suite, "aegis-legacy-rsa")
        self.assertNotEqual(r.client_transcript_hash, r.server_transcript_hash)

    def test_ablation_without_binding_succeeds(self):
        r = simulate_downgrade(CLIENT, ALL, "interop", transcript_binding=False)
        self.assertTrue(r.succeeded)
        self.assertFalse(r.detected)
        self.assertEqual(r.chosen_suite, "aegis-legacy-rsa")
        self.assertIn("ablation", r.reason)

    def test_policy_floor_refuses_even_without_binding(self):
        r = simulate_downgrade(CLIENT, ALL, "pq_required", transcript_binding=False)
        self.assertFalse(r.succeeded)
        self.assertTrue(r.refused)
        self.assertIn("policy floor", r.reason)


class Rotation(unittest.TestCase):
    def test_suite_rotates(self):
        seen = {suite_for_epoch(e) for e in range(3)}
        self.assertEqual(len(seen), 3)
        self.assertEqual(suite_for_epoch(0), suite_for_epoch(3))

    def test_adjacent_epochs_negotiate(self):
        for e in range(6):
            r = negotiate_epochs(e, e + 1)
            self.assertTrue(r.ok, (e, r.reason))
            self.assertTrue(SUITES[r.suite].quantum_resistant)

    def test_same_epoch_negotiates(self):
        self.assertTrue(negotiate_epochs(4, 4).ok)

    def test_skewed_epochs_refuse(self):
        for delta in (2, 3, 5):
            r = negotiate_epochs(0, delta)
            self.assertFalse(r.ok, delta)
            self.assertIn("epoch skew", r.reason)


class Hndl(unittest.TestCase):
    def test_classical_exposed_when_quantum_arrives_early(self):
        self.assertEqual(hndl_risk("tls13-x25519", 25, 10), 15.0)
        self.assertEqual(hndl_risk("aegis-legacy-rsa", 25, 10), 15.0)

    def test_classical_safe_if_secrecy_expires_first(self):
        self.assertEqual(hndl_risk("tls13-x25519", 5, 10), 0.0)

    def test_hybrid_and_pq_not_exposed_in_model(self):
        for name in ("aegis-hybrid-768", "aegis-hybrid-1024", "aegis-pq-only-768"):
            self.assertEqual(hndl_risk(name, 50, 1), 0.0, name)

    def test_calendar_year_accepted(self):
        self.assertEqual(hndl_risk("tls13-x25519", 25, 2036), 15.0)


class Benchmark(unittest.TestCase):
    def test_deterministic_and_json_serialisable(self):
        a, b = run_benchmark(seed=7), run_benchmark(seed=7)
        self.assertEqual(a, b)
        json.dumps(a)  # must not raise
        self.assertTrue(a["research_toy"])
        self.assertTrue(a["modelled_figures"])

    def test_shape_and_ratios(self):
        bench = run_benchmark(seed=1, trials=50)
        self.assertEqual(set(bench["suites"]), set(SUITES))
        base = bench["suites"]["tls13-x25519"]
        self.assertEqual(base["handshake_bytes_ratio_vs_tls13_baseline"], 1.0)
        hybrid = bench["suites"]["aegis-hybrid-768"]
        self.assertGreater(hybrid["handshake_bytes_modelled"],
                           base["handshake_bytes_modelled"])
        self.assertGreater(hybrid["handshake_bytes_ratio_vs_tls13_baseline"], 1.0)
        self.assertEqual(hybrid["flights"], 2)
        self.assertTrue(bench["hndl_table"])

    def test_attack_counts_honest(self):
        bench = run_benchmark(seed=3, trials=100)
        attacks = bench["attack_scenarios"]
        bound = attacks["downgrade_with_transcript_binding"]
        self.assertEqual(bound["succeeded"], 0)
        self.assertEqual(bound["detected"], bound["trials"])
        ablation = attacks["downgrade_without_transcript_binding_ablation"]
        self.assertEqual(ablation["succeeded"], ablation["trials"])
        stripping = attacks["suite_stripping_pq_required_floor"]
        self.assertEqual(stripping["succeeded"], 0)
        self.assertEqual(stripping["refused"], stripping["trials"])
        skew = attacks["epoch_skew"]
        self.assertEqual(skew["negotiated"] + skew["refused_epoch_skew"],
                         skew["trials"])
        self.assertGreater(skew["refused_epoch_skew"], 0)


if __name__ == "__main__":
    unittest.main()
