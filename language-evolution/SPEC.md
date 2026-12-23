# Language Evolution Protocol — Specification

Status: Experimental simulation specification. This document is written in
RFC style for readability; it is **not** an IETF RFC, was not reviewed by
any standards body, and describes a toy model, not a real network protocol.

## 1. Overview

A population of programmatic agents, grouped into communities, must
communicate a fixed set of meanings (by default 24 feature combinations
such as `red-circle`). No codebook is given in advance (except in the
fixed-protocol baseline, §7). Agents invent codes, successful codes spread
through interaction, isolated communities drift into dialects, and
translation between dialects is possible by pivoting through shared
meanings. There is no LLM anywhere in the loop; agents are dictionaries
plus the rules below.

## 2. Terminology

- **Meaning**: a non-empty string naming what is to be communicated.
- **Code**: a non-empty string over the alphabet `abcd` (invention uses
  lengths 2–4; mutation keeps lengths within 1–6).
- **Production**: an agent's meaning → code mapping.
- **Comprehension**: an agent's code → meaning mapping.
- **Community lexicon**: the majority code per meaning within a community;
  ties are broken lexicographically so the lexicon is deterministic.
- **Generation**: a fixed number of interactions followed by turnover (§5).

## 3. Code evolution rules

1. **Invention.** When a sender must produce a meaning it does not know, it
   invents a random code (length uniform in 2–4) that is not already in its
   own production vocabulary if the code space permits, records it, and
   sends it. The receiver almost certainly does not understand it yet.
2. **Learning on success.** If the receiver's comprehension of the code is
   exactly the intended meaning, the interaction succeeds and *both* agents
   record the meaning ↔ code pair. Success therefore reinforces a shared
   convention.
3. **Learning on failure (ostensive feedback).** If comprehension fails or
   gives the wrong meaning, the receiver is shown the intended meaning and
   learns the pair. This is a stated modelling assumption, not a claim
   about how real language acquisition works: without some feedback channel
   a purely arbitrary invented code could never spread.
4. **Homonymy.** Learning a code that previously meant something else
   overwrites comprehension (latest wins). Learning a new code for a known
   meaning removes the old code from comprehension if it pointed at that
   meaning. Ambiguity is thus resolved by recency, not negotiated.
5. **Shortening.** With probability `shorten_prob`, a sender whose code is
   longer than one symbol and whose shortened form is unambiguous in its
   own comprehension may send the shortened form instead. If that succeeds,
   both agents learn the short form — frequent, unambiguous codes can
   erode over time, at the risk of collisions.
6. **Mutation.** Mutation enters only through inheritance (§5): a copied
   code may suffer one edit (substitute, insert, or delete, length kept
   within 1–6, never empty).

## 4. Interaction protocol

Each interaction is one round:

1. Pick a sender uniformly at random. With probability `cross_rate`
   (and only if there is more than one community) pick a receiver from a
   different community; otherwise pick a different agent from the sender's
   community.
2. Sample a meaning with Zipf-like frequency: rank weights `1/(rank+1)`,
   so a few meanings dominate traffic and rare meanings stay unstable
   longer.
3. The sender produces a code (inventing if necessary, possibly shortened
   per §3.5); the receiver comprehends it.
4. Success is exact: guessed meaning equals intended meaning. Both agents'
   attempt counters increment; success counters increment on success.
5. Learning follows §3.2–3.3.

All randomness comes from a single `random.Random(seed)`, so a run is
fully deterministic per seed and configuration.

## 5. Generations and turnover

After each generation's interactions, a `turnover` fraction of each
community (rounded per community) is replaced by children. A child
inherits each of a randomly chosen parent's production entries with
probability `fidelity` (0.9 by default), each copied code then mutating
with probability `mutation_rate` (0.02 by default); comprehension is
rebuilt from production. Population size and community membership are
preserved. Turnover is what makes conventions *generational*: a code
survives only if learners keep re-acquiring it.

## 6. Dialect distance and translation

**Dialect distance** between two lexicons (or two agents) is, over the
meanings known to either side, the fraction where the codes differ or one
side is missing the meaning. It lies in [0, 1]; two empty lexicons have
distance 0. The reported per-generation value is the mean pairwise
distance between community lexicons (0.0 with a single community).

**Translation** pivots through meaning: to translate a code from lexicon A
to lexicon B, find the meaning whose A-code it is (lexicographically
smallest if homonymous) and return B's code for that meaning, or `None`
if either side does not know it. **Translation success** is measured each
generation by taking every meaning in community 0's lexicon, pivoting its
code into community 1's lexicon, requiring that to be community 1's code
for the same meaning, and pivoting back to the original code. The
`translator` flag is accepted for compatibility, but the metric is always
computed because it is measurement only — it never teaches any agent and
does not change the simulation. (With one community it is reported as 1.0
when the lexicon is non-empty, since there is nothing to mistranslate.)

Note what translation success does and does not show: because the pivot is
the shared meaning itself, a high score mostly says both communities have
*coverage* of the same meanings with unambiguous codes. It does not show
that an agent without access to the meaning could translate — bilingual
agents and meaning pivots are modelling devices here.

## 7. Fixed-protocol baseline

With `fixed=True`, every agent starts with identical preassigned unique
codes (length 3 over `abcd`, lexicographic assignment; 64 codes cover the
default 24 meanings) and shortening, mutation, and imperfect inheritance
are disabled. This is the no-evolution control: success and translation
should be perfect and dialect distance zero, which validates the harness
rather than saying anything about language.

## 8. Metrics

Per generation the simulation reports:

- `success` — fraction of interactions that succeeded.
- `cross_success` — same, restricted to cross-community interactions;
  `null` when there were none.
- `mean_code_length` — mean length over known production entries
  (0.0 if none).
- `distinct_codes_per_meaning` — mean, over meanings known by at least one
  agent, of the number of distinct codes in use for that meaning. Values
  near 1 indicate a settled convention; higher values indicate competing
  synonyms/dialects.
- `coverage` — fraction of agent–meaning pairs the agent knows.
- `dialect_distance` — §6.
- `translation_success` — §6.

Benchmarks (`benchmarks/bench.py`, `langevo bench`) average final-generation
metrics over at least 5 seeds for three scenarios: evolved-isolated
(`cross_rate=0`), evolved-mixing (`cross_rate=0.2`), and the fixed
protocol. Numbers are produced only by running the simulation; the
benchmark refuses to write results if the core module is absent.

## 9. Honest limits

- **Toy meanings.** Meanings are arbitrary labels (`red-circle`); there is
  no grounding, compositionality pressure, or semantics beyond identity.
  Nothing here models how real words acquire meaning.
- **Ostensive feedback.** Learning on failure assumes the receiver is told
  the intended meaning. Real emergence has no such oracle; results depend
  on this assumption.
- **No costs or pressures** beyond shortening: codes are free to send, so
  efficiency results are weak by construction.
- **Small, well-mixed populations.** Pairing is uniform within a community;
  there is no geography, social network structure, prestige, or identity.
- **Simulation, not evidence.** This is a research toy for exploring how
  conventions can form and diverge under stated rules. It is not evidence
  about human language evolution, and benchmark numbers describe this
  model only.
