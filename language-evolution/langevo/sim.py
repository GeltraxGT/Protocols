"""Simulation layer for Language Evolution (Slice B).

Agents in one or more communities repeatedly try to communicate meanings.
Successful codes spread because both parties learn them; failures also teach
the receiver under the contract's ostensive-feedback assumption (the receiver
is shown the intended meaning).  Isolated communities therefore tend to
settle on different codes (dialects), while cross-community contact pulls
lexicons together.  See SPEC.md for the full protocol and honest limits.

Everything is deterministic for a given seed: the only source of randomness
is ``random.Random(seed)`` created inside :func:`run_simulation`.
"""

from __future__ import annotations

import itertools
import random
from statistics import mean

from .core import (
    ALPHABET,
    Agent,
    code_efficiency,
    community_lexicon,
    inherit,
    interact,
    lexicon_distance,
    translate,
)

_COLOURS = ("red", "blue", "green", "yellow", "purple", "orange", "black", "white")
_SHAPES = ("circle", "square", "triangle", "star", "diamond", "ring", "cross", "wave")


def default_meanings(n: int = 24) -> list[str]:
    """Return ``n`` unique feature-combination meanings, e.g. ``"red-circle"``.

    Colours vary slowest, shapes fastest.  There are 64 base combinations;
    larger requests cycle with a numeric suffix so meanings stay unique.
    """
    if n < 1:
        raise ValueError("n must be at least 1")
    base = [f"{colour}-{shape}" for colour in _COLOURS for shape in _SHAPES]
    meanings: list[str] = []
    cycle = 1
    while len(meanings) < n:
        for item in base:
            meanings.append(item if cycle == 1 else f"{item}-{cycle}")
            if len(meanings) == n:
                break
        cycle += 1
    return meanings


def _make_agent(agent_id: str, community: str) -> Agent:
    """Construct an Agent, tolerating either defaulted or explicit fields."""
    try:
        return Agent(id=agent_id, community=community)
    except TypeError:
        return Agent(
            id=agent_id,
            community=community,
            production={},
            comprehension={},
            successes=0,
            attempts=0,
        )


def _fixed_codes(meanings: list[str]) -> dict[str, str]:
    """Identical preassigned unique codes for the fixed-protocol baseline.

    Length 3 over the alphabet (64 codes, enough for the default 24
    meanings); longer codes are used only if more meanings are requested.
    Assignment order is lexicographic over the alphabet, hence deterministic.
    """
    length = 3
    while len(ALPHABET) ** length < len(meanings):
        length += 1
    codes = (
        "".join(parts)
        for parts in itertools.product(ALPHABET, repeat=length)
    )
    return {meaning: code for meaning, code in zip(meanings, codes)}


def _translation_success(lex_a: dict[str, str], lex_b: dict[str, str]) -> float:
    """Fraction of lex_a meanings whose code round-trips through lex_b.

    For each meaning known in community A: pivot its code through the
    meaning into B's lexicon (``translate``), require that to be exactly
    B's code for the same meaning, then pivot back and require the original
    code.  This is a measurement only; it never teaches any agent.
    """
    if not lex_a:
        return 0.0
    ok = 0
    for meaning, code in lex_a.items():
        translated = translate(code, lex_a, lex_b)
        if translated is None or translated != lex_b.get(meaning):
            continue
        if translate(translated, lex_b, lex_a) == code:
            ok += 1
    return ok / len(lex_a)


def _validate(**params) -> None:
    if params["generations"] < 1:
        raise ValueError("generations must be at least 1")
    if params["communities"] < 1:
        raise ValueError("communities must be at least 1")
    if params["agents_per"] < 2:
        raise ValueError("agents_per must be at least 2 (sender != receiver)")
    if params["n_meanings"] < 1:
        raise ValueError("n_meanings must be at least 1")
    if params["interactions_per_generation"] < 1:
        raise ValueError("interactions_per_generation must be at least 1")
    for name in ("cross_rate", "turnover", "mutation_rate", "shorten_prob"):
        if not 0.0 <= params[name] <= 1.0:
            raise ValueError(f"{name} must be in [0, 1]")


def run_simulation(
    seed: int = 42,
    generations: int = 40,
    communities: int = 2,
    agents_per: int = 12,
    n_meanings: int = 24,
    interactions_per_generation: int = 600,
    cross_rate: float = 0.05,
    turnover: float = 0.1,
    mutation_rate: float = 0.02,
    shorten_prob: float = 0.05,
    fixed: bool = False,
    translator: bool = False,
) -> dict:
    """Run one deterministic simulation and return config/history/final/summary.

    ``translator`` is accepted for contract compatibility: translation
    success is always measured (it is measurement only and never changes
    agent behaviour), whether or not the flag is set.

    ``fixed=True`` is the no-evolution baseline: every agent starts with the
    identical preassigned unique codes, and shortening, mutation and
    imperfect inheritance are disabled so codes never change.
    """
    _validate(
        generations=generations,
        communities=communities,
        agents_per=agents_per,
        n_meanings=n_meanings,
        interactions_per_generation=interactions_per_generation,
        cross_rate=cross_rate,
        turnover=turnover,
        mutation_rate=mutation_rate,
        shorten_prob=shorten_prob,
    )
    rng = random.Random(seed)
    meanings = default_meanings(n_meanings)
    # Zipf-like meaning frequencies: rank weights 1/(rank+1).
    weights = [1.0 / (rank + 1) for rank in range(len(meanings))]

    community_names = [f"community-{i}" for i in range(communities)]
    groups: list[list[Agent]] = [
        [_make_agent(f"c{ci}-a{ai}", community_names[ci]) for ai in range(agents_per)]
        for ci in range(communities)
    ]
    if fixed:
        codes = _fixed_codes(meanings)
        for group in groups:
            for agent in group:
                for meaning, code in codes.items():
                    agent.learn(meaning, code)

    effective_shorten = 0.0 if fixed else shorten_prob
    history: list[dict] = []

    for generation in range(1, generations + 1):
        successes = attempts = 0
        cross_successes = cross_attempts = 0
        for _ in range(interactions_per_generation):
            sender_group = rng.randrange(communities)
            sender = rng.choice(groups[sender_group])
            cross = communities > 1 and rng.random() < cross_rate
            if cross:
                receiver_group = rng.choice(
                    [i for i in range(communities) if i != sender_group]
                )
                receiver = rng.choice(groups[receiver_group])
            else:
                receiver = rng.choice(
                    [a for a in groups[sender_group] if a is not sender]
                )
            meaning = rng.choices(meanings, weights=weights, k=1)[0]
            result = interact(
                sender,
                receiver,
                meaning,
                rng,
                learn_on_failure=True,
                shorten_prob=effective_shorten,
            )
            attempts += 1
            successes += int(result.success)
            if result.cross_community:
                cross_attempts += 1
                cross_successes += int(result.success)

        # Turnover: replace a fraction of each community with inherit()
        # children of current members (learners), keeping population size.
        replace_per = int(round(turnover * agents_per))
        if replace_per:
            for ci, group in enumerate(groups):
                snapshot = list(group)
                slots = rng.sample(range(agents_per), replace_per)
                for slot in slots:
                    parent = rng.choice(snapshot)
                    child_id = f"c{ci}-a{slot}-g{generation}"
                    if fixed:
                        child = inherit(
                            parent, child_id, rng, mutation_rate=0.0, fidelity=1.0
                        )
                    else:
                        child = inherit(
                            parent,
                            child_id,
                            rng,
                            mutation_rate=mutation_rate,
                            fidelity=0.9,
                        )
                    group[slot] = child

        all_agents = [agent for group in groups for agent in group]
        lexicons = [community_lexicon(group) for group in groups]
        if communities == 1:
            dialect = 0.0
            translation = 1.0 if lexicons[0] else 0.0
        else:
            dialect = mean(
                lexicon_distance(lexicons[i], lexicons[j])
                for i in range(communities)
                for j in range(i + 1, communities)
            )
            # Contract: pivot community 0 through community 1.
            translation = _translation_success(lexicons[0], lexicons[1])
        efficiency = code_efficiency(all_agents, meanings)
        history.append(
            {
                "generation": generation,
                "success": successes / attempts if attempts else 0.0,
                "cross_success": (
                    cross_successes / cross_attempts if cross_attempts else None
                ),
                "mean_code_length": efficiency["mean_code_length"],
                "distinct_codes_per_meaning": efficiency[
                    "distinct_codes_per_meaning"
                ],
                "coverage": efficiency["coverage"],
                "dialect_distance": dialect,
                "translation_success": translation,
            }
        )

    final = history[-1]
    tail = history[-5:]
    config = {
        "seed": seed,
        "generations": generations,
        "communities": communities,
        "agents_per": agents_per,
        "n_meanings": n_meanings,
        "interactions_per_generation": interactions_per_generation,
        "cross_rate": cross_rate,
        "turnover": turnover,
        "mutation_rate": mutation_rate,
        "shorten_prob": shorten_prob,
        "fixed": fixed,
        "translator": translator,
        "meanings": meanings,
    }
    summary = {
        "final_success": final["success"],
        "mean_success_last_5": mean(row["success"] for row in tail),
        "final_cross_success": final["cross_success"],
        "final_dialect_distance": final["dialect_distance"],
        "final_translation_success": final["translation_success"],
        "final_coverage": final["coverage"],
        "final_mean_code_length": final["mean_code_length"],
        "final_distinct_codes_per_meaning": final["distinct_codes_per_meaning"],
        "total_interactions": generations * interactions_per_generation,
    }
    return {
        "config": config,
        "history": history,
        "final": final,
        "summary": summary,
        # Extra (beyond the contract keys) so the CLI can show example
        # dialect codes without re-running the simulation.
        "lexicons": {
            community_names[i]: dict(sorted(lexicons[i].items()))
            for i in range(communities)
        },
    }


# --- Benchmark scenarios (shared by the CLI and benchmarks/bench.py) -------

SCENARIOS: dict[str, dict] = {
    "evolved-isolated": {"cross_rate": 0.0},
    "evolved-mixing": {"cross_rate": 0.2},
    "fixed-protocol": {"cross_rate": 0.2, "fixed": True},
}

_BENCH_METRICS = (
    "success",
    "cross_success",
    "dialect_distance",
    "translation_success",
    "coverage",
    "mean_code_length",
    "distinct_codes_per_meaning",
)


def run_benchmark(seeds: int = 5, generations: int = 40, base_seed: int = 42) -> dict:
    """Average each scenario's final-generation metrics over ``seeds`` seeds.

    Numbers come only from actually running :func:`run_simulation`; nothing
    is hard-coded.  ``cross_success`` averages over seeds that had cross
    attempts and is ``None`` when none did (e.g. the isolated scenario).
    """
    if seeds < 1:
        raise ValueError("seeds must be at least 1")
    seed_list = [base_seed + i for i in range(seeds)]
    scenarios = []
    for name, overrides in SCENARIOS.items():
        finals = [
            run_simulation(seed=s, generations=generations, **overrides)["final"]
            for s in seed_list
        ]
        averaged: dict[str, float | None] = {}
        for metric in _BENCH_METRICS:
            values = [row[metric] for row in finals if row[metric] is not None]
            averaged[metric] = mean(values) if values else None
        scenarios.append(
            {"name": name, "overrides": overrides, "final_mean": averaged}
        )
    return {
        "seeds": seed_list,
        "generations": generations,
        "scenarios": scenarios,
    }
