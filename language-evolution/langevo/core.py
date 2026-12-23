"""Core language-evolution primitives.

Agents invent short codes for meanings, learn from interactions (including
ostensive feedback on failure, a stated modelling assumption), form dialect
lexicons per community, and translate between dialects by pivoting through
meaning.  Python standard library only; all randomness flows through a
caller-supplied ``random.Random``-compatible object for determinism.
"""

from __future__ import annotations

import itertools
from collections import Counter
from dataclasses import dataclass, field

ALPHABET = "abcd"

__all__ = [
    "ALPHABET",
    "Agent",
    "InteractionResult",
    "code_efficiency",
    "community_lexicon",
    "dialect_distance",
    "inherit",
    "interact",
    "invent_code",
    "lexicon_distance",
    "mutate_code",
    "shorten_code",
    "translate",
]


def invent_code(rng, existing_codes=(), alphabet=ALPHABET, min_len=2,
                max_len=4, fixed_len=None):
    """Return a random code, avoiding ``existing_codes`` if possible.

    Length is uniform in ``[min_len, max_len]`` unless ``fixed_len`` is
    given.  Bounded random retries are followed by an exhaustive search of
    the code space (when it is small enough to enumerate), so a collision
    is returned only when the space is genuinely exhausted.
    """
    if not alphabet:
        raise ValueError("alphabet must be non-empty")
    if fixed_len is not None:
        if fixed_len < 1:
            raise ValueError("fixed_len must be >= 1")
        lengths = (fixed_len,)
    else:
        if min_len < 1:
            raise ValueError("min_len must be >= 1")
        if max_len < min_len:
            raise ValueError("max_len must be >= min_len")
        lengths = tuple(range(min_len, max_len + 1))

    existing = set(existing_codes)
    candidate = None
    for _ in range(100):
        length = lengths[0] if fixed_len is not None else rng.randint(
            min_len, max_len)
        candidate = "".join(rng.choice(alphabet) for _ in range(length))
        if candidate not in existing:
            return candidate

    # Random retries collided every time: search the space exhaustively
    # (bounded) before allowing a collision.
    space_size = sum(len(alphabet) ** n for n in lengths)
    if space_size <= 200_000:
        unused = [
            "".join(chars)
            for n in lengths
            for chars in itertools.product(alphabet, repeat=n)
            if "".join(chars) not in existing
        ]
        if unused:
            return rng.choice(unused)
    # Space exhausted (or too large to enumerate and retries all collided):
    # a collision is unavoidable / accepted.
    return candidate


def mutate_code(code, rng, alphabet=ALPHABET):
    """Return ``code`` with one edit: substitute, insert, or delete.

    The result always has length in ``1..6`` and is never empty: deletion
    is not offered at length 1 and insertion is not offered at length 6.
    """
    if not code:
        raise ValueError("code must be non-empty")
    if not alphabet:
        raise ValueError("alphabet must be non-empty")

    ops = ["substitute"]
    if len(code) < 6:
        ops.append("insert")
    if len(code) > 1:
        ops.append("delete")
    op = rng.choice(ops)

    if op == "substitute":
        pos = rng.randrange(len(code))
        alternatives = [c for c in alphabet if c != code[pos]]
        char = rng.choice(alternatives) if alternatives else code[pos]
        return code[:pos] + char + code[pos + 1:]
    if op == "insert":
        pos = rng.randrange(len(code) + 1)
        return code[:pos] + rng.choice(alphabet) + code[pos:]
    # delete
    pos = rng.randrange(len(code))
    return code[:pos] + code[pos + 1:]


def shorten_code(code):
    """Return ``code`` without its last symbol, or None if length <= 1."""
    if len(code) > 1:
        return code[:-1]
    return None


@dataclass
class Agent:
    """An agent with a production and a comprehension lexicon."""

    id: str
    community: str
    production: dict = field(default_factory=dict)      # meaning -> code
    comprehension: dict = field(default_factory=dict)   # code -> meaning
    successes: int = 0
    attempts: int = 0

    def produce(self, meaning, rng):
        """Return ``(code, invented)`` for ``meaning``, inventing if unknown."""
        if meaning in self.production:
            return self.production[meaning], False
        existing = set(self.production.values()) | set(self.comprehension)
        code = invent_code(rng, existing_codes=existing)
        self.learn(meaning, code)
        return code, True

    def comprehend(self, code):
        """Return the meaning this agent assigns to ``code``, or None."""
        return self.comprehension.get(code)

    def learn(self, meaning, code):
        """Record ``meaning`` <-> ``code`` in both directions.

        Latest wins for homonyms: if ``code`` previously meant another
        meaning, comprehension is overwritten.  If ``meaning`` previously
        had another code, that old code is removed from comprehension only
        if it still pointed at this meaning.
        """
        old_code = self.production.get(meaning)
        if old_code is not None and old_code != code:
            if self.comprehension.get(old_code) == meaning:
                del self.comprehension[old_code]
        self.production[meaning] = code
        self.comprehension[code] = meaning

    def knows(self, meaning):
        """Return True if this agent has a production code for ``meaning``."""
        return meaning in self.production


@dataclass(frozen=True)
class InteractionResult:
    sender_id: str
    receiver_id: str
    meaning: str
    code: str
    guessed: str | None
    success: bool
    invented: bool
    cross_community: bool


def interact(sender, receiver, meaning, rng, learn_on_failure=True,
             shorten_prob=0.0):
    """Run one sender/receiver interaction about ``meaning``.

    The sender produces a code (inventing one if needed); the receiver
    comprehends it; success iff the guess equals the meaning.  On success
    both agents learn ``(meaning, code)``.  On failure, if
    ``learn_on_failure``, the receiver learns the intended meaning/code
    (ostensive feedback -- a stated assumption of the model).  Attempts and
    successes are updated on both agents.

    With ``shorten_prob > 0`` and a code longer than one symbol, the sender
    may first try the shortened code, provided it is unambiguous in the
    sender's comprehension (unmapped, or already mapped to this meaning).
    Success then makes both agents learn the short form; on failure the
    sender keeps the long form (the receiver still learns the sent short
    form under ostensive feedback, so the short form can spread on a later
    successful attempt).
    """
    if not 0.0 <= shorten_prob <= 1.0:
        raise ValueError("shorten_prob must be in [0, 1]")

    code, invented = sender.produce(meaning, rng)

    if shorten_prob > 0.0 and len(code) > 1 and rng.random() < shorten_prob:
        short = shorten_code(code)
        if short is not None and sender.comprehension.get(short) in (
                None, meaning):
            code = short

    guessed = receiver.comprehend(code)
    success = guessed == meaning

    sender.attempts += 1
    receiver.attempts += 1
    if success:
        sender.successes += 1
        receiver.successes += 1
        sender.learn(meaning, code)
        receiver.learn(meaning, code)
    elif learn_on_failure:
        receiver.learn(meaning, code)

    return InteractionResult(
        sender_id=sender.id,
        receiver_id=receiver.id,
        meaning=meaning,
        code=code,
        guessed=guessed,
        success=success,
        invented=invented,
        cross_community=sender.community != receiver.community,
    )


def dialect_distance(a, b):
    """Fraction of meanings (known to either agent) where codes differ.

    A meaning known to only one side counts as differing.  Two agents that
    know nothing are at distance 0.0.
    """
    return lexicon_distance(a.production, b.production)


def lexicon_distance(lex_a, lex_b):
    """``dialect_distance`` over two meaning->code dicts."""
    meanings = set(lex_a) | set(lex_b)
    if not meanings:
        return 0.0
    differing = sum(1 for m in meanings if lex_a.get(m) != lex_b.get(m))
    return differing / len(meanings)


def community_lexicon(agents):
    """Majority code per meaning; ties broken lexicographically."""
    counts = {}
    for agent in agents:
        for meaning, code in agent.production.items():
            counts.setdefault(meaning, Counter())[code] += 1
    lexicon = {}
    for meaning, counter in counts.items():
        best = max(counter.values())
        lexicon[meaning] = min(
            code for code, n in counter.items() if n == best)
    return lexicon


def translate(code, source_lexicon, target_lexicon):
    """Translate ``code`` between lexicons by pivoting through meaning.

    Returns the target code for the meaning whose source code is ``code``,
    or None if either side is unknown.  Homonyms in the source resolve to
    the lexicographically smallest meaning, deterministically.
    """
    meanings = [m for m, c in source_lexicon.items() if c == code]
    if not meanings:
        return None
    meaning = min(meanings)
    return target_lexicon.get(meaning)


def inherit(parent, child_id, rng, mutation_rate=0.02, fidelity=0.9):
    """Create a child agent in the parent's community.

    Each production entry is copied with probability ``fidelity`` and then
    mutated with probability ``mutation_rate``; comprehension is rebuilt
    from the copied production entries.
    """
    child = Agent(id=child_id, community=parent.community)
    for meaning, code in parent.production.items():
        if rng.random() >= fidelity:
            continue
        if rng.random() < mutation_rate:
            code = mutate_code(code, rng)
        child.learn(meaning, code)
    return child


def code_efficiency(agents, meanings):
    """Summary metrics over a population and a meaning inventory.

    Returns ``mean_code_length`` (over known production entries, 0.0 if
    none), ``distinct_codes_per_meaning`` (mean over meanings known by at
    least one agent, 0.0 if none), and ``coverage`` (fraction of
    agent-meaning pairs known, 0.0 if there are no pairs).
    """
    agents = list(agents)
    meanings = list(meanings)

    lengths = [len(code) for agent in agents
               for code in agent.production.values()]
    mean_code_length = sum(lengths) / len(lengths) if lengths else 0.0

    distinct_counts = []
    for meaning in dict.fromkeys(meanings):
        codes = {agent.production[meaning] for agent in agents
                 if meaning in agent.production}
        if codes:
            distinct_counts.append(len(codes))
    distinct = (sum(distinct_counts) / len(distinct_counts)
                if distinct_counts else 0.0)

    total_pairs = len(agents) * len(meanings)
    known_pairs = sum(1 for agent in agents for meaning in meanings
                      if meaning in agent.production)
    coverage = known_pairs / total_pairs if total_pairs else 0.0

    return {
        "mean_code_length": mean_code_length,
        "distinct_codes_per_meaning": distinct,
        "coverage": coverage,
    }
