# Mirage Protocol — Threat Model

> ## ⚠ RESEARCH TOY — NOT A SECURITY PRODUCT
>
> **Nothing here protects anyone.** This document explains why the
> deniability concept modelled in this repository largely **fails**
> against the adversaries below. It is not a safety guide, not legal
> advice, and contains **no instructions to evade law** or defeat lawful
> process. If you face a real coercion, search, or disclosure situation,
> this repository cannot help you; a lawyer and established
> digital-safety organisations are the right route.

## 1. What is being modelled (and what is not)

Modelled: a container with a real volume and an innocent decoy volume
selected by different keys, optional cover traffic ("traffic mirages"),
decoy believability that decays without upkeep, and a detection
probability that rises with staleness, behavioural mismatch, and metadata
exposure. Compared against plain end-to-end encryption on identical
seeded demand.

Not modelled, and therefore not claimed: real cryptography (the layering
is a toy XOR-stream stand-in, **not cryptography**), real forensic
tooling, real network measurement, real human judgement, any specific
jurisdiction's law, and the social dynamics of a confrontation. Every
number the simulation emits is internal to the model.

## 2. Adversaries and pressures

### 2.1 Coercion

The `coercion` scenario models a demand to disclose a key and the
presentation of the decoy in response. What the model can show: whether
a decoy exists, how believable it scores, and what maintaining it cost.

What it cannot show, and must not be read as claiming:

- That presenting a decoy ends a real confrontation. A person who
  suspects a decoy may simply continue, escalate, or punish
  non-cooperation. Deniability against software is not deniability
  against a determined human with power over you.
- That disclosure is legally optional. Courts and statutes in many
  places can compel passwords/keys or penalise refusal, and presenting
  a decoy where full disclosure is legally required can itself be an
  offence (e.g. obstruction or contempt, depending on jurisdiction).
  This document gives no view on any specific law; get legal advice.
- That the existence of deniability tooling is neutral. Possessing or
  using such a tool can itself attract suspicion, adverse inference, or
  legal consequences in some contexts — the opposite of protection.

### 2.2 Forensic analysis

The `forensic` scenario models a device image analysed offline. A decoy
must survive questions a live presentation never faces: Are timestamps
internally consistent and consistent with the filesystem around them?
Does the decoy's content match the device's other artefacts (caches,
thumbnails, logs, backups, cloud sync, app state)? Is there unexplained
entropy, free-space patterning, or volume structure that suggests a
second volume? Does the decoy look *lived in* at the depth real use
leaves behind?

The model's stale-decoy and mismatch terms gesture at this; real
forensics is far richer. Decades of research on deniable storage show
the same pattern: hiding a volume's *existence* from offline analysis is
much harder than hiding its contents, and small inconsistencies are
enough to collapse the story.

### 2.3 Decoy detection

Detection is not one test but an accumulation of weak signals, any of
which can be decisive in combination:

- **Staleness** — decoy content older than the claimed pattern of use.
- **Thinness** — a decoy with the shape of a prop: too little content,
  too uniform, too on-message.
- **Inconsistency** — decoy story vs metadata, vs other apps, vs the
  user's observable behaviour (Section 2.5).
- **Structural tells** — container size, entropy, or layout that a plain
  container would not have.
- **Meta-tell** — the software itself advertises deniability features,
  inviting the question "where is the other volume?" A known deniable
  system gives an adversary reason to disbelieve any single volume.

The simulation compresses these into `detection_probability`; reality
does not compress, and an adversary needs only one signal the model
forgot.

### 2.4 Metadata

The `metadata_rich` scenario models a network observer who never sees
content. Endpoints, timing, message sizes, total volume, connection
patterns, and the fingerprint of the client itself can reveal who talks
to whom, when, and how much — often the operationally important facts.
Cover traffic (`deniable_mirage`) can blur some patterns at large
overhead cost, but it cannot erase endpoints, cannot make total volume
unremarkable if the mirage itself is distinctive, and does nothing about
metadata held by providers, peers' devices, or backups. Content
deniability with rich metadata is a locked diary carried in a glass box.

### 2.5 Behaviour

People leak what containers hide. A decoy claims a pattern of life; the
user's actual behaviour — when they are online, whom they meet, what
they react to, what they know that only the real volume could have told
them — either corroborates or contradicts it. Maintaining a decoy that
matches a real life is a second, unpaid job performed indefinitely
without mistakes (`maintenance_cost`, `usability_cost`), and a single
slip is retrospectively obvious. The `long_term` scenario exists because
time is the adversary: believability decays, upkeep fatigue grows, and
the probability of at least one inconsistency approaches certainty.

## 3. What deniability can and cannot claim

Can claim, inside this model only:

- A decoy volume can be *presented* and scored for believability.
- Cover traffic trades overhead for somewhat reduced metadata exposure.
- Costs (overhead, upkeep, usability) can be compared honestly against
  plain end-to-end encryption on identical seeded demand.

Cannot claim, anywhere:

- Protection against coercion, forensic analysis, metadata observation,
  or behavioural scrutiny in the real world.
- Legal safety: deniability does not override disclosure duties, court
  orders, border/search powers, or employer/school device rules, and
  attempting it where disclosure is required may be unlawful.
- Social safety: a detected or suspected decoy can escalate danger and
  destroy trust with family, colleagues, or officials.
- Cryptographic deniability: the toy layering provides none, and even
  research-grade deniable encryption does not solve Sections 2.1–2.5.

## 4. Assets, trust boundaries, assumptions

- **Asset (modelled):** the real volume's contents and the fact of its
  existence. In reality the user's safety and legal position matter
  more than either, and this toy protects none of them.
- **Trusted:** nothing and no one, for real purposes. Inside the model,
  the simulation code and seed are trusted to be deterministic.
- **Assumptions that fail in reality:** that the adversary accepts the
  first volume presented; that they lack metadata or forensic access;
  that the user maintains the decoy perfectly forever; that the law
  permits non-disclosure; that suspicion has no consequences. Each
  failed assumption is a scenario in which the concept collapses, which
  is the finding this project exists to demonstrate.

## 5. Ethics

Publishing a *simulation of failure* is defensible; publishing a tool
that invites reliance it cannot support would not be. Hence: prominent
research-toy labelling, toy cryptography labelled as such, losses
published alongside any wins, no operational deception guidance, and no
instructions to evade law. The ethical failure mode to avoid is a reader
mistaking a benchmark score for safety.

## 6. Legal and social limits (plain statement)

- Laws on compelled disclosure, device search, data retention, and
  obstruction vary widely and change; nothing here is legal advice.
- Where disclosure is legally required, presenting a decoy instead can
  create legal liability rather than remove it.
- Employers, schools, and platform providers may have contractual rights
  over devices/accounts that deniability would breach.
- Socially, a decoy is a lie maintained at scale; discovery damages
  relationships and credibility in ways no metric here captures.
- If any of these apply to a real situation, the correct move is
  qualified legal/professional advice, not a research toy.
