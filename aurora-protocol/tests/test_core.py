import json
import unittest

from aurora.core import (METRIC_KEYS, POLICIES, SCENARIOS, gps_availability_prob,
                         make_trace, radio_success_prob, regime, run_benchmark,
                         simulate)


class TestCore(unittest.TestCase):
    def test_determinism(self):
        a = run_benchmark(seeds=(1, 2))
        b = run_benchmark(seeds=(1, 2))
        self.assertEqual(json.dumps(a, sort_keys=True),
                         json.dumps(b, sort_keys=True))

    def test_identical_traces_across_policies(self):
        bench = run_benchmark(seeds=(3,))
        for cell in bench["cells"]:
            digests = {r["trace_digest"] for r in cell["results"].values()}
            self.assertEqual(digests, {cell["trace_digest"]})

    def test_storm_degrades_links(self):
        self.assertLess(radio_success_prob(8), radio_success_prob(1))
        self.assertLess(gps_availability_prob(8), gps_availability_prob(1))
        quiet = make_trace("quiet", 1)
        severe = make_trace("severe_storm", 1)
        self.assertGreater(max(severe.kp), max(quiet.kp) + 3)
        self.assertLess(simulate("naive", severe)["gps_availability"],
                        simulate("naive", quiet)["gps_availability"])
        self.assertLess(simulate("naive", severe)["delivery_rate"],
                        simulate("naive", quiet)["delivery_rate"])

    def test_metrics_keys_and_json(self):
        bench = run_benchmark(seeds=(1,))
        json.dumps(bench)  # must be JSON-serialisable
        for cell in bench["cells"]:
            for pol in POLICIES:
                for key in METRIC_KEYS:
                    self.assertIn(key, cell["results"][pol])
        self.assertEqual(set(bench["summary"]), set(SCENARIOS))

    def test_accounting(self):
        for scenario in SCENARIOS:
            trace = make_trace(scenario, 7)
            for pol in POLICIES:
                r = simulate(pol, trace)
                self.assertEqual(
                    r["generated"],
                    r["delivered"] + r["dropped"] + r["queued_at_end"],
                    f"{scenario}/{pol}")
                self.assertGreaterEqual(r["attempts"], r["delivered"])
                self.assertLessEqual(r["retransmissions"], r["attempts"])

    def test_naive_vs_aware_sanity(self):
        bench = run_benchmark(seeds=(1, 2, 3, 4, 5))
        severe = bench["summary"]["severe_storm"]
        # aware protects priority traffic in a severe storm...
        self.assertGreater(severe["aurora_aware"]["priority_delivery"],
                           severe["naive"]["priority_delivery"])
        self.assertEqual(severe["naive"]["degraded_ticks"], 0)
        self.assertGreater(severe["aurora_aware"]["degraded_ticks"], 0)
        # ...but pays for it on a false alarm (honest loss)
        fa = bench["summary"]["false_alarm"]
        self.assertGreater(fa["aurora_aware"]["false_degrades"], 0)
        self.assertEqual(fa["oracle"]["false_degrades"], 0)
        # cloudy hides the aurora: ablation degrades far less than aware
        cloudy = bench["summary"]["cloudy"]
        self.assertLess(cloudy["aurora_only"]["degraded_ticks"],
                        cloudy["aurora_aware"]["degraded_ticks"])

    def test_regimes_and_signals(self):
        self.assertEqual(regime(1.0, 1.0), "quiet")
        self.assertEqual(regime(6.0, 5.0), "storm")
        self.assertEqual(regime(4.0, 3.0), "building")
        self.assertEqual(regime(4.0, 5.0), "recovery")
        trace = make_trace("severe_storm", 2)
        self.assertTrue(all(0.0 <= k <= 9.0 for k in trace.kp))
        self.assertTrue(all(0.0 <= a <= 1.0 for a in trace.aurora))
        self.assertIn("storm", trace.regimes)

    def test_unknown_inputs(self):
        with self.assertRaises(ValueError):
            make_trace("hurricane", 1)
        with self.assertRaises(ValueError):
            simulate("psychic", make_trace("quiet", 1))


if __name__ == "__main__":
    unittest.main()
