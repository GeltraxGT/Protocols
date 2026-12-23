import unittest

from abacus import Abacus, run_benchmark, simulate
from abacus.sim import POLICIES, SCENARIOS


class Arithmetic(unittest.TestCase):
    def test_set_and_value_both_styles(self):
        for style in ("soroban", "suanpan"):
            for value in (0, 5, 9, 10, 47, 999, 123456):
                abacus = Abacus(rods=6, style=style)
                abacus.set_value(value)
                self.assertEqual(abacus.value(), value)
                self.assertEqual(abacus.check(), [])

    def test_add_vs_python_int(self):
        for style in ("soroban", "suanpan"):
            for start, operand in [
                (0, 0), (7, 5), (95, 7), (999, 1), (12345, 6789),
                (500, 500), (999999, 0),
            ]:
                abacus = Abacus(rods=7, style=style)
                abacus.set_value(start)
                trace = abacus.add(operand)
                self.assertEqual(abacus.value(), start + operand)
                self.assertEqual(trace["result"], start + operand)
                self.assertGreaterEqual(trace["moves"], 0)
                self.assertTrue(trace["steps"] or operand == 0)

    def test_subtract_vs_python_int(self):
        for start, operand in [(10, 1), (1000, 1), (12345, 6789), (500, 500)]:
            abacus = Abacus(rods=6)
            abacus.set_value(start)
            trace = abacus.subtract(operand)
            self.assertEqual(abacus.value(), start - operand)
            self.assertEqual(trace["result"], start - operand)

    def test_multiply_vs_python_int(self):
        for style in ("soroban", "suanpan"):
            for start, operand in [(0, 99), (7, 8), (123, 45), (999, 99), (1234, 0)]:
                abacus = Abacus(rods=8, style=style)
                abacus.set_value(start)
                trace = abacus.multiply(operand)
                self.assertEqual(abacus.value(), start * operand)
                self.assertEqual(trace["result"], start * operand)
                self.assertTrue(trace["steps"])

    def test_carry_propagation(self):
        abacus = Abacus(rods=6)
        abacus.set_value(999)
        trace = abacus.add(1)
        self.assertEqual(abacus.value(), 1000)
        self.assertEqual(trace["carries"], 3)
        # Each 9 -> 0 rod moves all five beads; final 0 -> 1 moves one.
        self.assertEqual(trace["moves"], 16)

    def test_borrow_propagation(self):
        abacus = Abacus(rods=6)
        abacus.set_value(1000)
        trace = abacus.subtract(1)
        self.assertEqual(abacus.value(), 999)
        self.assertEqual(trace["borrows"], 3)
        self.assertEqual(trace["carries"], trace["borrows"])

    def test_negative_operands_delegate(self):
        abacus = Abacus(rods=4)
        abacus.set_value(50)
        abacus.add(-20)
        self.assertEqual(abacus.value(), 30)
        abacus.subtract(-5)
        self.assertEqual(abacus.value(), 35)

    def test_overflow_and_negative_leave_state_unchanged(self):
        abacus = Abacus(rods=3)
        abacus.set_value(999)
        with self.assertRaises(OverflowError):
            abacus.add(1)
        with self.assertRaises(OverflowError):
            abacus.multiply(2)
        with self.assertRaises(OverflowError):
            abacus.set_value(1000)
        self.assertEqual(abacus.value(), 999)
        with self.assertRaises(ValueError):
            abacus.subtract(1000)
        self.assertEqual(abacus.value(), 999)

    def test_invalid_style_and_rods(self):
        with self.assertRaises(ValueError):
            Abacus(style="binary")
        with self.assertRaises(ValueError):
            Abacus(rods=0)


class CheckAndSlip(unittest.TestCase):
    def test_check_clean_canonical(self):
        for style in ("soroban", "suanpan"):
            abacus = Abacus(rods=4, style=style)
            abacus.set_value(5907)
            self.assertEqual(abacus.check(), [])

    def test_check_impossible_soroban_state(self):
        abacus = Abacus(rods=4, style="soroban")
        abacus.set_value(7)
        abacus.set_rod(3, heaven_active=0, earth_active=5)  # no 5th bead
        issues = abacus.check()
        self.assertTrue(any("impossible earth" in i for i in issues))

    def test_check_suanpan_non_canonical(self):
        abacus = Abacus(rods=4, style="suanpan")
        abacus.set_value(7)
        abacus.set_rod(3, heaven_active=0, earth_active=5)  # 5, wrong form
        self.assertTrue(any("non-canonical" in i for i in abacus.check()))

    def test_check_digit_over_nine_without_carry(self):
        abacus = Abacus(rods=4, style="suanpan")
        abacus.set_rod(3, heaven_active=2, earth_active=0)  # 10, uncarried
        self.assertTrue(any("> 9 without carry" in i for i in abacus.check()))

    def test_slip_changes_value_soroban_undetectable_by_position(self):
        abacus = Abacus(rods=4, style="soroban")
        abacus.set_value(42)
        result = abacus.slip(3, bead="earth", direction=1)
        self.assertEqual(abacus.value(), 43)
        self.assertEqual(result["issues"], [])  # valid digit, position silent

    def test_slip_into_non_canonical_suanpan_detected(self):
        abacus = Abacus(rods=4, style="suanpan")
        abacus.set_value(4)  # earth=4; one more earth bead is non-canonical
        result = abacus.slip(3, bead="earth", direction=1)
        self.assertEqual(abacus.value(), 5)
        self.assertTrue(result["issues"])
        self.assertTrue(abacus.check())

    def test_slip_physically_impossible_raises_unchanged(self):
        abacus = Abacus(rods=4, style="soroban")
        abacus.set_value(4)  # earth already at soroban max
        with self.assertRaises(ValueError):
            abacus.slip(3, bead="earth", direction=1)
        self.assertEqual(abacus.value(), 4)


class Simulation(unittest.TestCase):
    _bench = None

    @classmethod
    def bench(cls):
        if cls._bench is None:
            cls._bench = run_benchmark()
        return cls._bench

    def test_simulate_shape_and_determinism(self):
        first = simulate("soroban", "addition_chain", seed=42)
        second = simulate("soroban", "addition_chain", seed=42)
        self.assertEqual(first, second)
        for key in (
            "completed", "correct", "undetected_errors", "detected_errors",
            "mean_ops", "mean_ticks", "error_rate",
        ):
            self.assertIn(key, first)
        self.assertEqual(first["completed"], first["correct"])  # no faults
        self.assertEqual(first["error_rate"], 0.0)

    def test_simulate_rejects_unknown(self):
        with self.assertRaises(ValueError):
            simulate("quantum", "addition_chain")
        with self.assertRaises(ValueError):
            simulate("soroban", "teleportation")

    def test_benchmark_shape(self):
        bench = run_benchmark(seeds=(42, 43))
        self.assertEqual(bench["policies"], list(POLICIES))
        self.assertEqual(bench["scenarios"], list(SCENARIOS))
        for policy in POLICIES:
            for scenario in SCENARIOS:
                metrics = bench["results"][policy][scenario]
                self.assertGreater(metrics["completed"], 0)
                self.assertGreater(metrics["mean_ticks"], 0)

    def test_register_wins_throughput(self):
        bench = self.bench()
        for scenario in ("addition_chain", "multiplication", "large_numbers"):
            self.assertLess(
                bench["results"]["register"][scenario]["mean_ticks"],
                bench["results"]["soroban"][scenario]["mean_ticks"],
            )

    def test_suanpan_check_catches_slips_soroban_misses(self):
        bench = self.bench()
        noisy = {p: bench["results"][p]["noisy_operator"] for p in POLICIES}
        self.assertEqual(noisy["soroban"]["detected_errors"], 0)
        self.assertEqual(noisy["register"]["detected_errors"], 0)
        self.assertGreater(noisy["suanpan"]["detected_errors"], 0)
        # Detection is partial, not magic: most slips are still missed.
        self.assertGreater(
            noisy["suanpan"]["undetected_errors"],
            noisy["suanpan"]["detected_errors"],
        )
        # ...and it costs bead moves (corrections) plus check ticks.
        self.assertGreater(noisy["suanpan"]["mean_ops"], noisy["soroban"]["mean_ops"])
        self.assertGreater(
            noisy["suanpan"]["mean_ticks"], noisy["soroban"]["mean_ticks"]
        )

    def test_audit_visible_state_wins_at_tick_cost(self):
        bench = self.bench()
        audit = {p: bench["results"][p]["audit"] for p in POLICIES}
        self.assertEqual(audit["soroban"]["error_rate"], 0.0)
        self.assertEqual(audit["suanpan"]["error_rate"], 0.0)
        self.assertGreater(audit["register"]["error_rate"], 0.5)
        self.assertGreater(
            audit["soroban"]["mean_ticks"], audit["register"]["mean_ticks"]
        )


if __name__ == "__main__":
    unittest.main()
