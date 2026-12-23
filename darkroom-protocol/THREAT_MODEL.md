# Darkroom Protocol — Threat Model

> **RESEARCH TOY — simulation only. Not secure messaging. Do not use for
> real privacy.**

This document names the adversaries the simulation models, the attacks
it tries to measure, and — just as importantly — the attacks it does
*not* model, so that nobody mistakes a good simulation score for safety.

## 1. Assets and assumptions

What the parties want to protect, in the model:

- **The relationship itself**: that A and B communicate at all.
- **Rendezvous**: the ability to keep meeting at future drops.
- **Availability**: that a left message is actually there to pick up,
  not drowned in spam or expired.

Assumptions the model grants the defence for free — each one is a place
where reality is harder:

1. Both parties already share a secret nobody else knows (§5 attacks
   this assumption directly).
2. Both parties' clocks are roughly correct; skew is bounded and the
   `clock_skew` scenario explores what "roughly" can mean.
3. The derivation (§4 of `SPEC.md`) is one-way: a drop id reveals
   neither the secret nor other epochs' drops.
4. Drops themselves are honest mailboxes: they store and serve what was
   left, and they do not log, leak, or collude beyond what the observer
   model (§4) describes. A real drop operator is an adversary this
   model mostly declines to be.
5. Endpoints are uncompromised. A seized or malware-ridden device ends
   the story regardless of rendezvous cleverness.

## 2. Rendezvous prediction

**Attack.** The adversary learns where future rendezvous will happen
and is waiting there — to watch, to flood, or to impersonate a pickup.
Routes to prediction in the model:

- **Leaked schedule fragment** (the `predictor` scenario): some future
  drop ids escape — a screenshot, a backup, a careless log, one party's
  device briefly in other hands. Because drops are derived
  deterministically from secret + epoch, a leaked fragment is a map of
  exactly those epochs; the question the scenario measures is how much
  damage a fragment does before rotation moves past it.
- **Secret compromise**: total. Whoever holds the secret derives every
  drop, past and future, until the secret is replaced — and replacing
  it requires a rendezvous the adversary can also predict. There is no
  forward secrecy in this design as modelled, and the spec does not
  pretend otherwise.
- **Pattern inference**: if rotation, counters, or visit timing are
  predictable even without drop ids, the adversary can narrow where to
  watch. Deterministic derivation helps the parties and, if any input
  leaks, helps the adversary identically.

**Defences in the model.** Rotation bounds the useful life of a leaked
fragment; the tolerance window (SPEC §7) unfortunately extends it.
Nothing in the model detects prediction — a watched drop looks exactly
like an unwatched one — so the simulation measures damage, not
detection.

**Honest limit.** Prediction is this design's sharpest edge: the same
determinism that removes the directory concentrates all rendezvous
knowledge into one secret and one schedule.

## 3. Sybil flooding

**Attack.** The adversary creates many fake senders (Sybils) and floods
drops with spam, in the `sybil_flood` scenario. Goals: fill drops so
legitimate messages are refused or buried, exhaust the rate cap before
the real party arrives, or make pickup so noisy that rendezvous
effectively fails even if the real message is technically present.

**Defences in the model.** Postage (SPEC §8) makes each spam message
cost work, so flood volume costs the attacker linearly; rate caps bound
how much any drop will hold per epoch. The `darkroom_no_postage`
ablation exists to check whether postage is actually doing the work or
merely taxing legitimate senders.

**How it still fails.**

- Postage is a price, not a wall. A well-resourced flooder pays it; a
  poor legitimate sender on a weak device feels it more. Proof-of-work
  defences reliably discriminate by wealth and hardware.
- Rate caps are first-come-first-served: an attacker who arrives early
  in the epoch spends the cap, and the legitimate message is the one
  refused. The defence becomes the denial-of-service mechanism.
- Sybils are free to create in the model because identity is free —
  there is no directory to vouch for anyone, which was the point, and
  also the problem. Any real fix (reputation, admission, social-graph
  vouching) reintroduces a directory-shaped thing through the back
  door. See `WHY_NOT_YET.md`.

**Measured by**: spam delivered, rendezvous success under flood, and
the postage-on/postage-off comparison. A result where flooding wins is
a publishable result.

## 4. Traffic analysis at drops

**Attack.** The observer (SPEC §9, `observer_watch` scenario) watches
drops rather than contents: which drop got a leave, which got a pickup,
at what ticks, in what sizes and rhythms. Even with perfect content
protection — which this toy does not claim — the *pattern* links
parties: a leave at epoch *n*'s drop followed reliably by a pickup at
epoch *n+1*'s drop, repeated, is a relationship signature.

Aggravating factors in the model:

- **Rotation creates rhythm.** Regular epochs mean regular visits, and
  regularity is what correlation attacks eat.
- **The tolerance window multiplies sightings.** Checking neighbouring
  epochs' drops (SPEC §7) means one party appears at several related
  drops; an observer who sees the same visitor at adjacent drops learns
  the window, then the schedule, then the pair.
- **Empty visits still count.** Visiting a drop with nothing waiting
  tells the observer the party expected something — timing information
  even when no message exists.
- **Few users, weak cover.** Anonymity loves company. A drop system
  used by two people has a cover set of two, and no derivation trick
  fixes arithmetic.

**Defences in the model.** Rotation limits how long one drop can be
watched usefully; that is close to all. Cover traffic, randomised
visit timing, and padding are real techniques in real systems and are
deliberately not claimed here.

**Measured by**: observer link accuracy. **Honest limit**: this
observer is weaker than a global passive adversary who sees the whole
network. Beating this observer would prove little; losing to it proves
a lot, and either outcome is reported as measured.

## 5. Bootstrap / discovery problem

**The problem.** Darkroom assumes a shared secret (assumption 1, §1).
Establishing that secret is the hardest part of the whole system, and
the simulation does not solve it:

- The parties must meet, or communicate, *somehow* before the first
  drop can be derived. That first contact needs a channel — in person,
  or through exactly the kind of directory or platform Darkroom exists
  to avoid.
- Discovery is worse than bootstrap: finding a *new* party, one you
  share nothing with, without a directory is close to a contradiction.
  A directory is how strangers find each other; removing it removes
  stranger discovery, not just stranger surveillance.
- Secret replacement after compromise (§2) needs a rendezvous the
  adversary cannot predict, using a secret the adversary holds. The
  model offers no recovery story.
- Loss is permanent: lose the secret (new device, forgotten backup) and
  every future drop is underivable. There is no "forgot password" flow
  without someone who knows who you are — a directory again.

**Position of this project.** Bootstrap and discovery are named as
unsolved, out-of-scope problems, not waved at. Any future version that
claims otherwise must explain its first-contact story before its drop
derivation story. See `WHY_NOT_YET.md`.

## 6. Out of scope — attacks not modelled

For the avoidance of doubt, a good score in this simulation says
nothing about:

- endpoint compromise, malware, or device seizure;
- a malicious or coerced drop operator logging visitors (assumption 4);
- a global passive adversary correlating across the whole network;
- content confidentiality or authenticity — messages in the model are
  not a cryptographic design;
- coercion of a party to reveal the secret or the schedule;
- implementation bugs, side channels, or metadata in real transports;
- legal process against whoever runs drops in a real deployment.

## 7. Summary

| Threat | Scenario | Defence in model | Honest verdict |
| --- | --- | --- | --- |
| Rendezvous prediction | `predictor` | Rotation bounds leak lifetime | Determinism concentrates risk in one secret |
| Sybil flooding | `sybil_flood` | Postage + rate caps | A price, not a wall; caps can be spent by attackers |
| Traffic analysis | `observer_watch` | Rotation only | Rhythm and small cover sets link parties |
| Bootstrap / discovery | — (unsolved) | None | Assumed away; the hardest problem here |

The directory baseline (`directory` policy) is the control group for all
of this: it knows the graph by design, and in exchange it does not have
prediction, flooding-of-derived-drops, or bootstrap problems of this
shape. Darkroom's bet is that the trade is sometimes worth it. This
simulation's job is to price the trade, not to win the argument.
