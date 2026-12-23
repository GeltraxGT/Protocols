# Why Not Yet — Darkroom Protocol

> **RESEARCH TOY — simulation only. Not secure messaging. Do not use for
> real privacy.**

Darkroom Protocol is a simulation of rendezvous without a directory:
two parties sharing a secret derive rotating dead-drop meeting points
and exchange messages asynchronously. It is a good question and a fun
model. It is not a product, not a protocol ready for anyone's safety,
and not close. This document explains why, in the order the problems
would actually stop you.

## 1. Discovery: the directory was doing a job

Removing the directory removes its surveillance, and also its function.
A directory answers "how do I reach someone I have never met, or
someone whose address changed?" Darkroom's answer is: you cannot. Both
parties must already share a secret, which means they must already have
met or communicated through some other channel — very often the
directory-based platform they were trying to leave.

That is not a detail to patch later; it is the shape of the idea.
Directory-free rendezvous works, at best, for pre-existing
relationships with a secure first contact. Strangers, groups forming
for the first time, a journalist's new source, a support group's new
member — the cases where private communication matters most are
precisely the cases with no shared secret to derive drops from. Any
honest roadmap starts by admitting the addressable problem is "keeping
an existing relationship's rendezvous private", not "private
communication" in general.

And even that narrower problem has a tail: devices are lost, secrets
are forgotten, secrets are compromised. Every recovery path — backup,
escrow, re-discovery, "prove it's you" — needs someone or something
that knows who you are. That is a directory wearing a recovery costume.

## 2. Abuse: no directory means no bouncer

Spam, flooding, and harassment control in real systems lean heavily on
identity: accounts that can be rate-limited, reported, and banned.
Darkroom has no accounts. A drop accepts whoever derived it and paid
postage. The simulation's defences — proof-of-work-style postage and
per-drop rate caps — are prices and quotas, and both fail in known
ways (see `THREAT_MODEL.md` §3):

- Postage charges everyone, so it charges the poor sender on the old
  phone more, in battery and time, than it charges a flooder with a
  rack of hardware. Anti-spam that discriminates by wealth is a policy
  choice, not a solution.
- Rate caps can be spent by the attacker first, turning the defence
  into the denial-of-service.
- Sybil identities are free, because identity itself is free here.
  Every known fix — reputation, vouching, admission control, social
  graph — reintroduces a directory-shaped authority, with its own
  surveillance and exclusion problems, now unexamined because it
  arrived as an "abuse fix".

A system that cannot answer "what stops a determined flooder, and what
does that answer cost legitimate users?" is not ready to carry anyone's
real messages. This simulation measures the flooding; it does not
solve it.

## 3. The observer does not need your contents

Even granting perfect content protection — which this toy does not
provide or claim — drops leak patterns: leaves, pickups, timing,
rhythm, empty visits. Rotation helps and also creates the metronome
that correlation attacks follow. The tolerance window that rescues
clock-skewed rendezvous multiplies a party's sightings across related
drops. And anonymity needs a crowd: a drop system with few users gives
each user a tiny cover set, so the observer's linking problem is easy
arithmetic, not hard cryptanalysis.

Real anonymous-communication systems spend decades on cover traffic,
mixing, padding, and latency budgets to fight exactly this. Darkroom
as modelled spends a rotation schedule. The `observer_watch` scenario
measures link accuracy against a deliberately modest observer; doing
well against it would be the beginning of the argument, not the end.

## 4. One secret, no recovery, no forward secrecy

All rendezvous knowledge concentrates in one shared secret. Leak a
schedule fragment and those epochs are mapped; leak the secret and
every epoch, past and future, is mapped, with no in-band way to agree
a new secret the adversary cannot also derive. There is no forward
secrecy, no post-compromise recovery, and no detection: a watched drop
looks like any other drop. Real secure-messaging designs treat key
compromise as a when, and engineer recovery. This model treats it as
game over and says so.

## 5. Years of hardening — what "ready" would actually take

Suppose the idea survived §§1–4 on paper. Between a simulation and
something a person could trust with their safety lies, roughly:

- a real cryptographic design (derivation, message protection,
  authenticity) reviewed by people who break such designs for a living;
- a bootstrap and recovery story that does not smuggle a directory back
  in unexamined;
- an abuse story whose costs to legitimate users are measured, not
  asserted;
- traffic-analysis defences evaluated against a global observer, with
  a user population large enough to provide cover — a chicken-and-egg
  problem no launch plan waves away;
- implementations on real devices with real clocks, real battery
  budgets, real network metadata, and the side channels that come with
  them;
- independent audits, reproducible builds, a vulnerability-disclosure
  process, and the operational maturity to run drops without becoming
  the logging adversary the threat model assumed away;
- and time: years of adversarial attention, because the systems people
  trust earned it by surviving scrutiny, not by publishing a spec.

None of that is a reason not to explore the idea. All of it is a reason
not to ship the exploration as protection.

## 6. What this project is for

Pricing a trade-off honestly. The directory baseline will win on
latency and reliability and lose on "who knows the graph"; Darkroom
will win some rendezvous privacy and lose on empty visits, expiry,
skew fragility, flood exposure, and observer linkability — by amounts
the benchmark measures rather than asserts. If the numbers say the
trade is bad, that is a successful result: a priced idea is worth more
than a vibes-based one, and the next design starts from the price list.

Until the discovery, abuse, observer, and recovery problems have
answers that survive hostile review — years of hardening, by any
honest calendar — Darkroom stays where this banner puts it: a research
toy, labelled as one, in every document, demo, and result it produces.
