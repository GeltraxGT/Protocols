"""Slice A tests: GF(256), Shamir split/combine, padding, simulation."""

import itertools
import random
import unittest

import prism
from prism.gf256 import gf_div, gf_mul, gf_pow
from prism.shamir import (
    Share,
    combine,
    combine_message,
    pad_to_bucket,
    split,
    split_message,
    unpad,
)
from prism.sim import POLICIES, SCENARIOS, rotate_channels, run_simulation


class TestGF256(unittest.TestCase):
    def test_known_aes_values(self):
        # FIPS-197 worked examples for poly 0x11b.
        self.assertEqual(gf_mul(0x57, 0x83), 0xC1)
        self.assertEqual(gf_mul(0x57, 0x13), 0xFE)
        self.assertEqual(gf_mul(0x57, 0x02), 0xAE)
        self.assertEqual(gf_mul(0x57, 0x04), 0x47)
        self.assertEqual(gf_mul(0x57, 0x08), 0x8E)
        self.assertEqual(gf_mul(0x57, 0x10), 0x07)

    def test_identities(self):
        for a in range(256):
            self.assertEqual(gf_mul(a, 0), 0)
            self.assertEqual(gf_mul(0, a), 0)
            self.assertEqual(gf_mul(a, 1), a)
            self.assertEqual(gf_pow(a, 0), 1)
            self.assertEqual(gf_pow(a, 1), a)
            self.assertEqual(gf_div(0, a) if a else 0, 0)

    def test_inverse_every_nonzero(self):
        for a in range(1, 256):
            inv = gf_div(1, a)
            self.assertEqual(gf_mul(a, inv), 1)
            self.assertEqual(gf_div(a, a), 1)
            self.assertEqual(gf_pow(a, 255), 1)  # multiplicative group order
            self.assertEqual(gf_pow(a, 254), inv)
            self.assertEqual(gf_div(gf_mul(a, 0x53), 0x53), a)

    def test_commutative_and_distributive(self):
        rng = random.Random(7)
        for _ in range(500):
            a, b, c = (rng.randrange(256) for _ in range(3))
            self.assertEqual(gf_mul(a, b), gf_mul(b, a))
            self.assertEqual(
                gf_mul(a, b ^ c), gf_mul(a, b) ^ gf_mul(a, c)
            )
            self.assertEqual(gf_pow(a, 5), gf_mul(gf_mul(gf_mul(gf_mul(a, a), a), a), a) if a else 0)

    def test_generator_3_is_primitive(self):
        seen = {gf_pow(3, i) for i in range(255)}
        self.assertEqual(len(seen), 255)
        self.assertNotIn(0, seen)
        self.assertEqual(gf_pow(3, 255), 1)

    def test_zero_and_range_errors(self):
        with self.assertRaises(ZeroDivisionError):
            gf_div(1, 0)
        with self.assertRaises(ZeroDivisionError):
            gf_div(0, 0)
        self.assertEqual(gf_pow(0, 5), 0)
        for bad in (-1, 256, 1000):
            with self.assertRaises(ValueError):
                gf_mul(bad, 1)
            with self.assertRaises(ValueError):
                gf_div(1, bad)
            with self.assertRaises(ValueError):
                gf_pow(bad, 2)
        with self.assertRaises(ValueError):
            gf_pow(2, -1)


class TestShamir(unittest.TestCase):
    def test_all_subsets_k3_n5(self):
        secret = b"split-spectrum secret!"
        shares = split(secret, 3, 5, rng=random.Random(42))
        self.assertEqual([s.index for s in shares], [1, 2, 3, 4, 5])
        self.assertTrue(all(s.threshold == 3 for s in shares))
        self.assertTrue(all(len(s.data) == len(secret) for s in shares))
        combos = list(itertools.combinations(shares, 3))
        self.assertEqual(len(combos), 10)
        for combo in combos:
            self.assertEqual(combine(list(combo)), secret)
        # More than k also reconstructs, in any order.
        self.assertEqual(combine(shares), secret)
        self.assertEqual(combine(list(reversed(shares))), secret)
        self.assertEqual(combine(shares[:4]), secret)

    def test_k1_every_share_is_secret(self):
        secret = b"threshold one"
        shares = split(secret, 1, 4, rng=random.Random(1))
        for share in shares:
            self.assertEqual(share.data, secret)
            self.assertEqual(combine([share]), secret)

    def test_k_equals_n(self):
        secret = bytes(range(256))
        shares = split(secret, 5, 5, rng=random.Random(2))
        self.assertEqual(combine(shares), secret)
        with self.assertRaises(ValueError):
            combine(shares[:4])

    def test_random_messages_lengths_0_to_5000(self):
        rng = random.Random(99)
        for length in (0, 1, 2, 3, 17, 64, 255, 256, 1000, 4096, 5000):
            secret = rng.randbytes(length)
            shares = split(secret, 3, 5, rng=random.Random(length))
            self.assertEqual(combine(shares[1:4]), secret, length)
            self.assertEqual(combine([shares[4], shares[0], shares[2]]), secret)

    def test_default_rng_round_trip_and_randomised(self):
        secret = b"default rng uses secrets module"
        a = split(secret, 3, 5)
        b = split(secret, 3, 5)
        self.assertEqual(combine(a[:3]), secret)
        self.assertEqual(combine(b[2:]), secret)
        # Two independent splits must not produce identical shares.
        self.assertNotEqual([s.data for s in a], [s.data for s in b])

    def test_seeded_rng_deterministic_and_getrandbits_only(self):
        secret = b"deterministic under a seeded rng"
        a = split(secret, 2, 3, rng=random.Random(1234))
        b = split(secret, 2, 3, rng=random.Random(1234))
        self.assertEqual(a, b)

        class BitsOnly:
            def __init__(self):
                self._r = random.Random(5)

            def getrandbits(self, bits):
                return self._r.getrandbits(bits)

        shares = split(secret, 2, 3, rng=BitsOnly())
        self.assertEqual(combine(shares[:2]), secret)

    def test_fewer_than_k_raises_and_reveals_nothing(self):
        secret = b"\x00" * 32
        shares = split(secret, 3, 5, rng=random.Random(3))
        for r in (0, 1, 2):
            for combo in itertools.combinations(shares, r):
                with self.assertRaises(ValueError):
                    combine(list(combo))
        # k-1 shares of an all-zero secret look uniformly random:
        # they must not simply be (or contain) the secret.
        for share in shares:
            self.assertNotEqual(share.data, secret)

    def test_split_validation(self):
        for k, n in ((0, 5), (6, 5), (3, 0), (3, 256), (-1, 3), (1, 256)):
            with self.assertRaises(ValueError, msg=(k, n)):
                split(b"x", k, n)
        with self.assertRaises(ValueError):
            split("not bytes", 2, 3)
        # Boundary: k=n=255 is legal.
        shares = split(b"edge", 255, 255, rng=random.Random(0))
        self.assertEqual(len(shares), 255)
        self.assertEqual(shares[-1].index, 255)
        self.assertEqual(combine(shares), b"edge")

    def test_combine_validation(self):
        shares = split(b"validate me", 3, 5, rng=random.Random(8))
        with self.assertRaises(ValueError):  # duplicate indices
            combine([shares[0], shares[0], shares[1]])
        with self.assertRaises(ValueError):  # index 0
            combine([Share(0, 3, shares[0].data), shares[1], shares[2]])
        with self.assertRaises(ValueError):  # index out of range
            combine([Share(256, 3, shares[0].data), shares[1], shares[2]])
        with self.assertRaises(ValueError):  # mismatched lengths
            combine([shares[0], shares[1], Share(3, 3, b"short")])
        with self.assertRaises(ValueError):  # mismatched thresholds
            combine([shares[0], shares[1],
                     Share(3, 2, shares[2].data)])
        with self.assertRaises(ValueError):  # empty
            combine([])


class TestPaddingAndMessages(unittest.TestCase):
    def test_bucket_sizes(self):
        cases = [
            (0, 64), (1, 64), (60, 64), (61, 256), (252, 256),
            (253, 1024), (1020, 1024), (1021, 4096), (4092, 4096),
            (4093, 8192), (8188, 8192), (8189, 12288),
        ]
        for length, bucket in cases:
            padded = pad_to_bucket(b"x" * length)
            self.assertEqual(len(padded), bucket, length)
            self.assertEqual(unpad(padded), b"x" * length)

    def test_unpad_validation(self):
        for bad in (b"", b"\x00\x00", b"\x00\x00\x00\x05ab",
                    (100).to_bytes(4, "big") + b"short"):
            with self.assertRaises(ValueError):
                unpad(bad)
        self.assertEqual(unpad(pad_to_bucket(b"")), b"")

    def test_split_message_equal_share_lengths(self):
        for length in (0, 10, 60, 61, 200, 2000, 5000):
            msg = random.Random(length).randbytes(length)
            shares = split_message(msg, 3, 5, rng=random.Random(11))
            lengths = {len(s.data) for s in shares}
            self.assertEqual(len(lengths), 1, length)
            self.assertEqual(lengths.pop(), len(pad_to_bucket(msg)))
            self.assertEqual(combine_message(shares[:3]), msg)
            self.assertEqual(combine_message(shares[2:]), msg)
            with self.assertRaises(ValueError):
                combine_message(shares[:2])


class TestSimulation(unittest.TestCase):
    def test_policies_and_scenarios_exact(self):
        self.assertEqual(
            POLICIES, ("prism", "prism_wide", "single_e2e", "replicated")
        )
        self.assertEqual(
            SCENARIOS,
            ("clean", "lossy", "outage", "compromise_1", "compromise_2",
             "colluding_k", "metadata_observer"),
        )

    def test_result_shape_bounds_and_determinism(self):
        keys = {
            "policy", "scenario", "trials", "reconstruction_rate",
            "compromise_rate", "overhead_ratio", "mean_latency_ticks",
            "metadata_exposure", "shares_sent", "shares_needed",
        }
        for policy in POLICIES:
            for scenario in SCENARIOS:
                result = run_simulation(policy, scenario)
                self.assertEqual(set(result), keys)
                self.assertEqual(result["policy"], policy)
                self.assertEqual(result["scenario"], scenario)
                self.assertEqual(result["trials"], 400)
                for rate in ("reconstruction_rate", "compromise_rate",
                             "metadata_exposure"):
                    self.assertGreaterEqual(result[rate], 0.0)
                    self.assertLessEqual(result[rate], 1.0)
                self.assertGreater(result["overhead_ratio"], 0)
                self.assertGreater(result["mean_latency_ticks"], 0)
                self.assertGreaterEqual(
                    result["shares_sent"], result["shares_needed"]
                )
                # Deterministic per seed.
                self.assertEqual(result, run_simulation(policy, scenario))
                self.assertEqual(
                    result, run_simulation(policy, scenario, seed=42)
                )

    def test_shares_sent_and_needed(self):
        expected = {
            "prism": (5, 3), "prism_wide": (9, 5),
            "single_e2e": (1, 1), "replicated": (5, 1),
        }
        for policy, (sent, needed) in expected.items():
            result = run_simulation(policy, "clean")
            self.assertEqual(
                (result["shares_sent"], result["shares_needed"]),
                (sent, needed),
            )

    def test_clean_reconstructs_everything(self):
        for policy in POLICIES:
            result = run_simulation(policy, "clean")
            self.assertEqual(result["reconstruction_rate"], 1.0)
            self.assertEqual(result["compromise_rate"], 0.0)

    def test_compromise_thresholds(self):
        # Prism k=3: 1 or 2 read channels reveal nothing; k colluding
        # channels compromise fully.  Same for prism_wide k=5.
        for policy in ("prism", "prism_wide"):
            self.assertEqual(
                run_simulation(policy, "compromise_1")["compromise_rate"], 0.0
            )
            self.assertEqual(
                run_simulation(policy, "compromise_2")["compromise_rate"], 0.0
            )
            self.assertEqual(
                run_simulation(policy, "colluding_k")["compromise_rate"], 1.0
            )
        # Single channel / replicated copies: one read is everything.
        for policy in ("single_e2e", "replicated"):
            for scenario in ("compromise_1", "compromise_2", "colluding_k"):
                self.assertEqual(
                    run_simulation(policy, scenario)["compromise_rate"], 1.0,
                    (policy, scenario),
                )
        # Compromise does not stop delivery.
        for policy in POLICIES:
            for scenario in ("compromise_1", "compromise_2", "colluding_k",
                             "metadata_observer"):
                self.assertEqual(
                    run_simulation(policy, scenario)["reconstruction_rate"],
                    1.0, (policy, scenario),
                )

    def test_monotonic_compromise(self):
        for policy in POLICIES:
            rates = [
                run_simulation(policy, s)["compromise_rate"]
                for s in ("clean", "compromise_1", "compromise_2",
                          "colluding_k")
            ]
            self.assertEqual(rates, sorted(rates), policy)

    def test_lossy_and_outage(self):
        # Lossy p=0.25/channel: prism usually still gets 3 of 5, and
        # beats the single channel; replication is most available.
        prism_lossy = run_simulation("prism", "lossy", trials=2000)
        single_lossy = run_simulation("single_e2e", "lossy", trials=2000)
        repl_lossy = run_simulation("replicated", "lossy", trials=2000)
        self.assertGreater(prism_lossy["reconstruction_rate"], 0.8)
        self.assertLess(prism_lossy["reconstruction_rate"], 1.0)
        self.assertGreater(
            prism_lossy["reconstruction_rate"],
            single_lossy["reconstruction_rate"],
        )
        self.assertGreater(
            repl_lossy["reconstruction_rate"],
            prism_lossy["reconstruction_rate"],
        )
        # Outage: 2 prism channels down still leaves exactly k=3;
        # the single channel is down with p=0.4.
        self.assertEqual(
            run_simulation("prism", "outage")["reconstruction_rate"], 1.0
        )
        self.assertEqual(
            run_simulation("prism_wide", "outage")["reconstruction_rate"], 1.0
        )
        single_outage = run_simulation("single_e2e", "outage", trials=2000)
        self.assertGreater(single_outage["reconstruction_rate"], 0.4)
        self.assertLess(single_outage["reconstruction_rate"], 0.8)

    def test_overhead_and_metadata(self):
        prism_r = run_simulation("prism", "clean")
        wide_r = run_simulation("prism_wide", "clean")
        single_r = run_simulation("single_e2e", "clean")
        repl_r = run_simulation("replicated", "clean")
        # 200B message, 256B bucket: prism sends 5 x 256B shares.
        self.assertAlmostEqual(prism_r["overhead_ratio"], 5 * 256 / 200)
        self.assertAlmostEqual(wide_r["overhead_ratio"], 9 * 256 / 200)
        self.assertAlmostEqual(single_r["overhead_ratio"], 1.0)
        self.assertAlmostEqual(repl_r["overhead_ratio"], 5.0)
        self.assertGreater(prism_r["overhead_ratio"],
                           single_r["overhead_ratio"])
        # Metadata: prism exposes no complete tuple; single/replicated
        # carry the full routing header on every copy.
        self.assertLess(prism_r["metadata_exposure"],
                        single_r["metadata_exposure"])
        self.assertEqual(prism_r["metadata_exposure"], 0.0)
        self.assertEqual(wide_r["metadata_exposure"], 0.0)
        self.assertEqual(single_r["metadata_exposure"], 1.0)
        self.assertEqual(repl_r["metadata_exposure"], 1.0)
        observed = run_simulation("prism", "metadata_observer")
        self.assertEqual(observed["metadata_exposure"], 0.0)
        self.assertEqual(observed["compromise_rate"], 0.0)

    def test_sim_validation(self):
        with self.assertRaises(ValueError):
            run_simulation("nope", "clean")
        with self.assertRaises(ValueError):
            run_simulation("prism", "nope")
        with self.assertRaises(ValueError):
            run_simulation("prism", "clean", trials=0)


class TestRotateChannels(unittest.TestCase):
    def test_deterministic_distinct_in_range(self):
        for epoch in range(10):
            chosen = rotate_channels(20, 5, epoch, seed=3)
            self.assertEqual(chosen, rotate_channels(20, 5, epoch, seed=3))
            self.assertEqual(len(chosen), 5)
            self.assertEqual(len(set(chosen)), 5)
            self.assertTrue(all(0 <= c < 20 for c in chosen))

    def test_changes_with_epoch_and_seed(self):
        epochs = [set(rotate_channels(20, 5, e)) for e in range(6)]
        for a, b in zip(epochs, epochs[1:]):
            self.assertNotEqual(a, b)
        self.assertNotEqual(
            set(rotate_channels(20, 5, 0, seed=0)),
            set(rotate_channels(20, 5, 0, seed=1)),
        )

    def test_rotate_validation(self):
        self.assertEqual(sorted(rotate_channels(5, 5, 0)), [0, 1, 2, 3, 4])
        for args in ((0, 1, 0), (5, 0, 0), (5, 6, 0), (5, 3, -1)):
            with self.assertRaises(ValueError, msg=args):
                rotate_channels(*args)


class TestPackageSurface(unittest.TestCase):
    def test_reexports_and_banner(self):
        for name in ("Share", "split", "combine", "split_message",
                     "combine_message", "run_simulation", "POLICIES",
                     "SCENARIOS"):
            self.assertTrue(hasattr(prism, name), name)
        self.assertIn("RESEARCH TOY", prism.__doc__)
        shares = prism.split_message(b"via package", 3, 5,
                                     rng=random.Random(4))
        self.assertEqual(prism.combine_message(shares[:3]), b"via package")


if __name__ == "__main__":
    unittest.main()
