# Language Evolution — Build Contract (binding)

GeltraxGT only. Python stdlib only. Simulation, programmatic agents, no LLM.
No backdating, no farming. Real PRs/issues only. MIT.
Owner confirmation (2026-12-12): "I confirm you may go ahead in all ten crazy-slate-4 clones despite the execution-risk check: write and run code, PRs, merge, benchmarks, deploy Pages"

## Idea
Agents evolve their own protocol language. Sender/receiver pairs invent codes
for meanings, successful codes spread, isolated communities form dialects,
and translation between dialects emerges via bilingual agents / meaning pivot.

## Core (Slice A) — langevo/core.py, langevo/__init__.py
- ALPHABET = "abcd". Meanings are non-empty strings (e.g. "red-circle").
- invent_code(rng, existing_codes=(), alphabet=ALPHABET, min_len=2, max_len=4) -> str:
  random code not in existing_codes if possible (bounded retries, then allow
  collision only if space exhausted). Length uniform in [min_len, max_len]
  unless caller passes fixed_len.
- mutate_code(code, rng, alphabet=ALPHABET) -> str: one edit (substitute /
  insert / delete, respecting length 1..6); never returns empty.
- shorten_code(code) -> str|None: code[:-1] if len>1 else None.
- Agent dataclass: id str, community str, production dict[str,str]
  (meaning->code), comprehension dict[str,str] (code->meaning), successes int,
  attempts int. Methods:
  - produce(meaning, rng) -> tuple[str,bool]: (code, invented). Invents and
    records if meaning unknown.
  - comprehend(code) -> str|None.
  - learn(meaning, code) -> None: set both directions; if code previously meant
    another meaning, comprehension overwritten (homonymy resolved latest-wins);
    if meaning previously had another code, old code removed from comprehension
    only if it pointed at this meaning.
  - knows(meaning) -> bool.
- InteractionResult frozen dataclass: sender_id, receiver_id, meaning, code,
  guessed (str|None), success bool, invented bool, cross_community bool.
- interact(sender, receiver, meaning, rng, learn_on_failure=True,
  shorten_prob=0.0) -> InteractionResult:
  sender produces; receiver comprehends; success iff guessed == meaning.
  On success both learn(meaning, code). On failure, if learn_on_failure,
  receiver learns the intended meaning/code (ostensive feedback) — stated
  assumption. attempts/successes updated on both. With shorten_prob>0 and
  len(code)>1, sender may first try shortened code if it is unambiguous in
  sender comprehension; success then makes both learn the short form.
- dialect_distance(a, b) -> float in [0,1]: over meanings known to either
  agent (production), fraction where codes differ or one side missing.
  Both empty -> 0.0.
- community_lexicon(agents) -> dict[str,str]: majority code per meaning
  (ties broken lexicographically for determinism).
- lexicon_distance(lex_a, lex_b) -> float: same definition over dicts.
- translate(code, source_lexicon, target_lexicon) -> str|None: pivot via
  meaning: find meaning whose source code == code, return target code for it;
  None if either side unknown. Deterministic if homonyms (lexicographically
  smallest meaning).
- inherit(parent, child_id, rng, mutation_rate=0.02, fidelity=0.9) -> Agent:
  child in parent's community; each production entry copied with prob fidelity,
  then mutated with prob mutation_rate; comprehension rebuilt.
- code_efficiency(agents, meanings) -> dict: {mean_code_length (over known
  production entries, 0.0 if none), distinct_codes_per_meaning (mean over
  meanings known by >=1 agent), coverage (fraction agent-meaning pairs known)}.

## Simulation (Slice B) — langevo/sim.py, langevo/cli.py, SPEC.md, benchmarks/
- default_meanings(n=24) -> list[str]: feature combos e.g. colour-shape.
- run_simulation(seed=42, generations=40, communities=2, agents_per=12,
  n_meanings=24, interactions_per_generation=600, cross_rate=0.05,
  turnover=0.1, mutation_rate=0.02, shorten_prob=0.05, fixed=False,
  translator=False) -> dict with keys: config echo, history (list per
  generation: generation, success, cross_success (None if no cross attempts),
  mean_code_length, distinct_codes_per_meaning, coverage, dialect_distance
  (mean pairwise community-lexicon distance; 0.0 if 1 community),
  translation_success), final (last history row), summary.
  - Meanings sampled Zipf-like (rank weights 1/(rank+1)) deterministically.
  - Within-community pairs mostly; cross pairs with prob cross_rate.
  - Each generation end: turnover fraction replaced by inherit() children
    (learners), keeping population size.
  - fixed=True: every agent starts with identical preassigned unique codes
    (length 3 over alphabet, enough for 24 meanings), no invention/shortening/
    mutation/turnover change to codes (inherit fidelity 1.0, mutation 0).
  - translator=True: after evolution, measure translation_success by pivoting
    community 0 lexicon codes through community 1 lexicon and checking the
    meaning round-trips; also each generation. Without translator flag still
    compute the metric (it is measurement only) — document this.
  - Deterministic per seed (random.Random(seed) only).
- CLI: bin/langevo demo|bench (also python3 -m langevo.cli). demo prints a
  short generation table + example dialect codes; bench prints JSON table of
  scenarios. Exit 0 ok, 2 usage, 1 error.
- benchmarks/bench.py: scenarios evolved-isolated (cross_rate=0),
  evolved-mixing (cross_rate=0.2), fixed protocol; seeds averaged >=5;
  writes benchmarks/results.json, prints table. No fabricated numbers: if core
  missing, exit 2 without writing results.
- SPEC.md: RFC-style (explicitly not IETF): code evolution rules, interaction
  protocol, dialect distance, translation, metrics, honest limits (toy
  meanings, ostensive feedback assumption, simulation).

## Demo (Slice C) — web/, index.html
- Self-contained vanilla JS simulation mirroring core rules (invention,
  learning on failure, communities, cross-talk slider, generations), labelled
  in-browser simulation, zero external resources, loading state, keyboard +
  reduced-motion support, status in words not colour alone.
- Visual: agents grouped by community, code labels for a few meanings per
  community showing dialect divergence, success/distance charts or readouts,
  play/pause/step/reset, cross-talk + mutation controls.
- index.html at repo root redirects to web/. Favicon inline/data or file.

## Tests
- tests/test_core.py (A), tests/test_sim.py (B), tests/test_demo.py (C:
  static checks of web files). unittest, deterministic, fast (<30s total).
- CI: Python 3.10 + 3.12, python -m unittest discover -s tests -v.
