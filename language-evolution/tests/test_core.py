import random
import unittest
from dataclasses import FrozenInstanceError

from langevo import (
    ALPHABET,
    Agent,
    InteractionResult,
    code_efficiency,
    community_lexicon,
    dialect_distance,
    inherit,
    interact,
    invent_code,
    lexicon_distance,
    mutate_code,
    shorten_code,
    translate,
)
from langevo.core import ALPHABET as CORE_ALPHABET


def agent(agent_id="a1", community="north", pairs=None):
    a = Agent(id=agent_id, community=community)
    for meaning, code in (pairs or {}).items():
        a.learn(meaning, code)
    return a


class InventCodeTest(unittest.TestCase):
    def test_alphabet_and_lengths(self):
        self.assertEqual(ALPHABET, "abcd")
        self.assertEqual(CORE_ALPHABET, "abcd")
        rng = random.Random(1)
        lengths = set()
        for _ in range(200):
            code = invent_code(rng)
            self.assertTrue(2 <= len(code) <= 4)
            self.assertTrue(set(code) <= set(ALPHABET))
            lengths.add(len(code))
        self.assertEqual(lengths, {2, 3, 4})

    def test_fixed_len(self):
        rng = random.Random(2)
        for _ in range(50):
            self.assertEqual(len(invent_code(rng, fixed_len=3)), 3)
            self.assertEqual(
                len(invent_code(rng, min_len=2, max_len=4, fixed_len=1)), 1)

    def test_avoids_existing(self):
        rng = random.Random(3)
        existing = {"aa", "ab", "ac", "ad", "ba"}
        for _ in range(100):
            code = invent_code(rng, existing_codes=existing, fixed_len=2)
            self.assertNotIn(code, existing)

    def test_finds_last_unused_code(self):
        # Only "bb" is free in a 1-symbol... 2-symbol space over "ab".
        existing = {"aa", "ab", "ba"}
        for seed in range(20):
            code = invent_code(random.Random(seed), existing_codes=existing,
                               alphabet="ab", fixed_len=2)
            self.assertEqual(code, "bb")

    def test_collision_only_when_space_exhausted(self):
        code = invent_code(random.Random(4), existing_codes={"a", "b"},
                           alphabet="ab", fixed_len=1)
        self.assertIn(code, {"a", "b"})

    def test_deterministic_per_seed(self):
        self.assertEqual(invent_code(random.Random(7)),
                         invent_code(random.Random(7)))

    def test_invalid_arguments(self):
        rng = random.Random(0)
        with self.assertRaises(ValueError):
            invent_code(rng, alphabet="")
        with self.assertRaises(ValueError):
            invent_code(rng, min_len=0)
        with self.assertRaises(ValueError):
            invent_code(rng, min_len=3, max_len=2)
        with self.assertRaises(ValueError):
            invent_code(rng, fixed_len=0)


class MutateAndShortenTest(unittest.TestCase):
    def test_mutate_length_bounds_and_nonempty(self):
        rng = random.Random(5)
        for code in ("a", "ab", "abcd", "abcdab"):
            for _ in range(200):
                mutated = mutate_code(code, rng)
                self.assertTrue(1 <= len(mutated) <= 6)
                self.assertTrue(set(mutated) <= set(ALPHABET))
                # One edit: length changes by at most one.
                self.assertLessEqual(abs(len(mutated) - len(code)), 1)

    def test_mutate_single_char_never_deletes_to_empty(self):
        rng = random.Random(6)
        for _ in range(100):
            self.assertGreaterEqual(len(mutate_code("a", rng)), 1)

    def test_mutate_max_length_never_inserts(self):
        rng = random.Random(6)
        for _ in range(100):
            self.assertLessEqual(len(mutate_code("abcdab", rng)), 6)

    def test_mutate_deterministic_and_validates(self):
        self.assertEqual(mutate_code("abc", random.Random(9)),
                         mutate_code("abc", random.Random(9)))
        with self.assertRaises(ValueError):
            mutate_code("", random.Random(0))
        with self.assertRaises(ValueError):
            mutate_code("ab", random.Random(0), alphabet="")

    def test_shorten(self):
        self.assertEqual(shorten_code("abc"), "ab")
        self.assertEqual(shorten_code("ab"), "a")
        self.assertIsNone(shorten_code("a"))
        self.assertIsNone(shorten_code(""))


class AgentTest(unittest.TestCase):
    def test_defaults(self):
        a = Agent(id="x", community="c")
        self.assertEqual(a.production, {})
        self.assertEqual(a.comprehension, {})
        self.assertEqual((a.successes, a.attempts), (0, 0))
        self.assertFalse(a.knows("red-circle"))
        self.assertIsNone(a.comprehend("ab"))

    def test_produce_invents_then_reuses(self):
        a = agent()
        code, invented = a.produce("red-circle", random.Random(10))
        self.assertTrue(invented)
        self.assertTrue(a.knows("red-circle"))
        self.assertEqual(a.comprehend(code), "red-circle")
        again, invented_again = a.produce("red-circle", random.Random(11))
        self.assertEqual(again, code)
        self.assertFalse(invented_again)

    def test_produce_avoids_known_codes(self):
        a = agent(pairs={"m1": "aa", "m2": "ab"})
        seen = {"aa", "ab"}
        rng = random.Random(12)
        for i in range(20):
            code, invented = a.produce("m%d" % (i + 3), rng)
            self.assertTrue(invented)
            self.assertNotIn(code, seen)
            seen.add(code)

    def test_learn_both_directions(self):
        a = agent()
        a.learn("red-circle", "abc")
        self.assertEqual(a.production["red-circle"], "abc")
        self.assertEqual(a.comprehend("abc"), "red-circle")

    def test_learn_homonymy_latest_wins(self):
        a = agent(pairs={"m1": "ab"})
        a.learn("m2", "ab")
        self.assertEqual(a.comprehend("ab"), "m2")
        # m1 production is untouched; only comprehension was overwritten.
        self.assertEqual(a.production["m1"], "ab")

    def test_learn_replacing_code_removes_old_comprehension(self):
        a = agent(pairs={"m1": "ab"})
        a.learn("m1", "cd")
        self.assertEqual(a.production["m1"], "cd")
        self.assertIsNone(a.comprehend("ab"))
        self.assertEqual(a.comprehend("cd"), "m1")

    def test_learn_replacing_code_keeps_old_if_repointed(self):
        a = agent(pairs={"m1": "ab", "m2": "ab"})  # comprehension ab->m2
        a.learn("m1", "cd")
        # "ab" pointed at m2, not m1, so it must survive.
        self.assertEqual(a.comprehend("ab"), "m2")


class InteractTest(unittest.TestCase):
    def test_success_when_receiver_knows_code(self):
        sender = agent("s", "north", {"red-circle": "abc"})
        receiver = agent("r", "north", {"red-circle": "abc"})
        result = interact(sender, receiver, "red-circle", random.Random(0))
        self.assertIsInstance(result, InteractionResult)
        self.assertTrue(result.success)
        self.assertEqual(result.guessed, "red-circle")
        self.assertEqual(result.code, "abc")
        self.assertFalse(result.invented)
        self.assertFalse(result.cross_community)
        self.assertEqual((sender.attempts, sender.successes), (1, 1))
        self.assertEqual((receiver.attempts, receiver.successes), (1, 1))

    def test_result_is_frozen(self):
        result = interact(agent("s", "n", {"m": "ab"}),
                          agent("r", "n", {"m": "ab"}), "m",
                          random.Random(0))
        with self.assertRaises(FrozenInstanceError):
            result.success = False

    def test_failure_with_ostensive_learning(self):
        sender = agent("s", "north", {"red-circle": "abc"})
        receiver = agent("r", "south")
        result = interact(sender, receiver, "red-circle", random.Random(0))
        self.assertFalse(result.success)
        self.assertIsNone(result.guessed)
        self.assertTrue(result.cross_community)
        # Receiver learned the intended mapping despite failing.
        self.assertEqual(receiver.production["red-circle"], "abc")
        self.assertEqual(receiver.comprehend("abc"), "red-circle")
        self.assertEqual((sender.attempts, sender.successes), (1, 0))
        self.assertEqual((receiver.attempts, receiver.successes), (1, 0))
        # A repeat interaction now succeeds.
        retry = interact(sender, receiver, "red-circle", random.Random(0))
        self.assertTrue(retry.success)

    def test_failure_without_learning(self):
        sender = agent("s", "north", {"m": "abc"})
        receiver = agent("r", "north", {"other": "abc"})
        result = interact(sender, receiver, "m", random.Random(0),
                          learn_on_failure=False)
        self.assertFalse(result.success)
        self.assertEqual(result.guessed, "other")
        self.assertFalse(receiver.knows("m"))

    def test_invention_is_reported_and_learned(self):
        sender = agent("s", "north")
        receiver = agent("r", "north")
        result = interact(sender, receiver, "blue-square", random.Random(3))
        self.assertTrue(result.invented)
        self.assertFalse(result.success)
        self.assertEqual(sender.production["blue-square"], result.code)
        self.assertEqual(receiver.production["blue-square"], result.code)

    def test_shortening_success_adopts_short_form(self):
        sender = agent("s", "north", {"m": "abc"})
        receiver = agent("r", "north", {"m": "ab"})
        result = interact(sender, receiver, "m", random.Random(0),
                          shorten_prob=1.0)
        self.assertTrue(result.success)
        self.assertEqual(result.code, "ab")
        self.assertEqual(sender.production["m"], "ab")
        self.assertEqual(receiver.production["m"], "ab")
        self.assertIsNone(sender.comprehend("abc"))

    def test_shortening_blocked_when_ambiguous_for_sender(self):
        sender = agent("s", "north", {"m": "abc", "other": "ab"})
        receiver = agent("r", "north", {"m": "abc"})
        result = interact(sender, receiver, "m", random.Random(0),
                          shorten_prob=1.0)
        self.assertEqual(result.code, "abc")
        self.assertTrue(result.success)
        self.assertEqual(sender.production["m"], "abc")

    def test_shortening_failure_keeps_sender_long_form(self):
        sender = agent("s", "north", {"m": "abc"})
        receiver = agent("r", "north")
        result = interact(sender, receiver, "m", random.Random(0),
                          shorten_prob=1.0)
        self.assertEqual(result.code, "ab")
        self.assertFalse(result.success)
        self.assertEqual(sender.production["m"], "abc")
        # Ostensive feedback taught the receiver the sent short form, so a
        # repeat shortened attempt succeeds and the sender adopts it.
        retry = interact(sender, receiver, "m", random.Random(0),
                         shorten_prob=1.0)
        self.assertTrue(retry.success)
        self.assertEqual(sender.production["m"], "ab")

    def test_no_shortening_by_default_or_at_length_one(self):
        sender = agent("s", "north", {"m": "abc", "n": "a"})
        receiver = agent("r", "north", {"m": "abc", "n": "a"})
        self.assertEqual(
            interact(sender, receiver, "m", random.Random(0)).code, "abc")
        self.assertEqual(
            interact(sender, receiver, "n", random.Random(0),
                     shorten_prob=1.0).code, "a")

    def test_invalid_shorten_prob(self):
        with self.assertRaises(ValueError):
            interact(agent("s", "n"), agent("r", "n"), "m",
                     random.Random(0), shorten_prob=1.5)


class DistanceAndLexiconTest(unittest.TestCase):
    def test_dialect_distance(self):
        a = agent("a", "n", {"m1": "aa", "m2": "bb", "m3": "cc"})
        b = agent("b", "s", {"m1": "aa", "m2": "dd", "m4": "ee"})
        # Union {m1,m2,m3,m4}; differ on m2, m3 (missing), m4 (missing).
        self.assertEqual(dialect_distance(a, b), 0.75)
        self.assertEqual(dialect_distance(a, a), 0.0)
        self.assertEqual(dialect_distance(agent("x", "n"), agent("y", "s")),
                         0.0)
        self.assertEqual(dialect_distance(a, agent("y", "s")), 1.0)

    def test_lexicon_distance(self):
        self.assertEqual(lexicon_distance({}, {}), 0.0)
        self.assertEqual(lexicon_distance({"m": "aa"}, {"m": "aa"}), 0.0)
        self.assertEqual(lexicon_distance({"m": "aa"}, {"m": "bb"}), 1.0)
        self.assertAlmostEqual(
            lexicon_distance({"m1": "aa", "m2": "bb"}, {"m1": "aa"}), 0.5)

    def test_community_lexicon_majority_and_tie_break(self):
        agents = [
            agent("a", "n", {"m1": "bb", "m2": "cc"}),
            agent("b", "n", {"m1": "aa", "m2": "cc"}),
            agent("c", "n", {"m1": "bb"}),
        ]
        # m1: bb wins 2-1. m2: cc unanimous among knowers.
        self.assertEqual(community_lexicon(agents),
                         {"m1": "bb", "m2": "cc"})
        tied = [agent("a", "n", {"m": "bb"}), agent("b", "n", {"m": "aa"})]
        self.assertEqual(community_lexicon(tied), {"m": "aa"})
        self.assertEqual(community_lexicon([]), {})


class TranslateTest(unittest.TestCase):
    def test_pivot_through_meaning(self):
        source = {"red-circle": "abc", "blue-square": "abd"}
        target = {"red-circle": "cab", "blue-square": "dab"}
        self.assertEqual(translate("abc", source, target), "cab")
        self.assertEqual(translate("dab", target, source), "abd")

    def test_unknown_either_side(self):
        self.assertIsNone(translate("zzz", {"m": "abc"}, {"m": "cab"}))
        self.assertIsNone(translate("abc", {"m": "abc"}, {"other": "cab"}))
        self.assertIsNone(translate("abc", {}, {}))

    def test_homonym_deterministic_smallest_meaning(self):
        source = {"b-meaning": "ab", "a-meaning": "ab"}
        target = {"a-meaning": "aa", "b-meaning": "bb"}
        self.assertEqual(translate("ab", source, target), "aa")


class InheritTest(unittest.TestCase):
    def test_perfect_fidelity_no_mutation_copies_all(self):
        parent = agent("p", "north", {"m1": "abc", "m2": "abd"})
        child = inherit(parent, "c1", random.Random(0),
                        mutation_rate=0.0, fidelity=1.0)
        self.assertEqual(child.id, "c1")
        self.assertEqual(child.community, "north")
        self.assertEqual(child.production, parent.production)
        self.assertEqual(child.comprehension, parent.comprehension)
        self.assertEqual((child.successes, child.attempts), (0, 0))
        # Child lexicons are copies, not aliases.
        child.learn("m3", "aaa")
        self.assertNotIn("m3", parent.production)

    def test_zero_fidelity_copies_nothing(self):
        parent = agent("p", "north", {"m1": "abc"})
        child = inherit(parent, "c1", random.Random(0), fidelity=0.0)
        self.assertEqual(child.production, {})
        self.assertEqual(child.comprehension, {})

    def test_mutation_rate_one_changes_codes_but_keeps_meanings(self):
        parent = agent("p", "north",
                       {"m%d" % i: "abc" for i in range(10)})
        child = inherit(parent, "c1", random.Random(1),
                        mutation_rate=1.0, fidelity=1.0)
        self.assertEqual(set(child.production), set(parent.production))
        for code in child.production.values():
            self.assertTrue(1 <= len(code) <= 6)
        # Comprehension rebuilt from production (latest homonym wins).
        for code, meaning in child.comprehension.items():
            self.assertEqual(child.production[meaning], code)

    def test_deterministic_per_seed(self):
        parent = agent("p", "north",
                       {"m%d" % i: "ab" for i in range(10)})
        one = inherit(parent, "c", random.Random(42))
        two = inherit(parent, "c", random.Random(42))
        self.assertEqual(one.production, two.production)


class CodeEfficiencyTest(unittest.TestCase):
    def test_metrics(self):
        agents = [
            agent("a", "n", {"m1": "aa", "m2": "bbb"}),
            agent("b", "n", {"m1": "aa", "m2": "ccc"}),
            agent("c", "n", {"m1": "dddd"}),
        ]
        result = code_efficiency(agents, ["m1", "m2", "m3"])
        # Lengths 2,3,2,3,4 -> 14/5.
        self.assertAlmostEqual(result["mean_code_length"], 14 / 5)
        # m1: {aa, dddd}=2, m2: {bbb, ccc}=2, m3 unknown -> mean 2.
        self.assertAlmostEqual(result["distinct_codes_per_meaning"], 2.0)
        # 5 known of 3 agents x 3 meanings.
        self.assertAlmostEqual(result["coverage"], 5 / 9)

    def test_empty_population(self):
        result = code_efficiency([], ["m1"])
        self.assertEqual(result, {"mean_code_length": 0.0,
                                  "distinct_codes_per_meaning": 0.0,
                                  "coverage": 0.0})

    def test_no_known_meanings(self):
        result = code_efficiency([agent("a", "n")], ["m1", "m2"])
        self.assertEqual(result["mean_code_length"], 0.0)
        self.assertEqual(result["distinct_codes_per_meaning"], 0.0)
        self.assertEqual(result["coverage"], 0.0)
        self.assertEqual(code_efficiency([agent("a", "n")], [])["coverage"],
                         0.0)


if __name__ == "__main__":
    unittest.main()
