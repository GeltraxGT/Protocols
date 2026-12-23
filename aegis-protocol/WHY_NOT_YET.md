# Why Not Yet — why the world is not using this tomorrow

> **RESEARCH TOY — simulation only. Not cryptography. Do not use in production.**
> Sizes/costs for X25519 / ML-KEM / ML-DSA etc. are *modelled* from public
> known figures, clearly labelled. No real post-quantum implementation is
> claimed or shipped.

Aegis is a simulation, so the short answer is "because it is a toy". The
longer, useful answer is why the *real* version of these ideas — hybrid
classical + post-quantum handshakes everywhere — takes years even though the
algorithms now exist. The points below are general, well-known facts about
the migration, labelled as such; this document deliberately contains no
citations, statistics, or dates it cannot stand behind.

## Post-quantum migration takes years

Cryptography is load-bearing infrastructure. Every TLS library, browser,
phone, server, embedded device, smart card, and forgotten appliance that
speaks a handshake protocol has to be updated, tested, and deployed — and
much of that fleet updates slowly or never. Previous algorithm migrations in
widely deployed protocols have taken years from standard to default, and PQ
migration touches key establishment, signatures, certificates, and stored
data at once. Planning horizons are long precisely because of
harvest-now-decrypt-later: data with a long secrecy lifetime cannot wait for
the fleet to finish.

## Handshake size and latency

The modelled figures in `SPEC.md` are the core of the problem. An X25519
share is 32 B; an ML-KEM-768 encapsulation key is 1184 B and its ciphertext
1088 B (ML-KEM-1024: 1568 B each); an ML-DSA-65 signature is 3309 B against
64 B for Ed25519 — all modelled from public known figures. A hybrid
handshake therefore moves roughly an order of magnitude more
key-establishment bytes, and PQ signatures multiply authentication bytes
far beyond that. On fast links this is noise; on lossy, high-latency, or
metered links it is extra round trips when flights no longer fit in one
packet, more retransmissions, and slower connection setup — multiplied by
every connection, everywhere, forever. Compute cost also rises, which
matters on constrained devices and at handshake-heavy edges.

## Fragmentation

Larger first flights fragment — across packets, across record layers, across
middlebox buffers with fixed assumptions. Fragmentation interacts badly
with loss (lose one fragment, retransmit the flight), with UDP-based
transports that must handle amplification limits, and with any path element
that assumed a ClientHello fits in a single packet. None of this is fatal;
all of it is engineering that has to be done and measured per deployment,
which is why "just turn on hybrid" is a project, not a flag.

## Standardisation status

The algorithm standards exist: ML-KEM is standardised as FIPS 203 and
ML-DSA as FIPS 204 (general known facts). But a standardised algorithm is
not a standardised *handshake*: how hybrid key shares are combined in TLS,
how suites are identified and negotiated, and how downgrade protection
composes are covered by hybrid-TLS drafts and ongoing standards work rather
than one finished, universally implemented specification. Implementers
reasonably wait for stable, reviewed specifications before shipping wire
formats they will have to support for a decade — and early deployments that
guess differently create interop debt.

## Middlebox ossification

The path between client and server is full of boxes that inspect, classify,
or "helpfully" rewrite handshake traffic. Historically, such middleboxes
have broken when handshake messages grew or gained unfamiliar extensions,
causing failures that operators fix by disabling the new feature. That
dynamic — ossification — means deployability is negotiated with the
installed base, not just with the peer. Larger PQ flights stress exactly
the assumptions ossified paths rely on, so rollout needs measurement,
fallbacks, and patience.

## Library and HSM support

Production cryptography runs in audited libraries and often in hardware:
HSMs, secure elements, and accelerators that hold keys and perform
operations. Those ecosystems must implement the new algorithms, validate
them (certification regimes move slowly), and expose them through APIs that
applications already use. Until the library/HSM layer is boring and
available everywhere a deployment needs it, application teams cannot adopt
PQ suites no matter how good the algorithms are — and hand-rolling them is
how implementation bugs (see `THREAT_MODEL.md`) happen.

## The cost of agility itself

Aegis makes agility look free: a registry entry, a rotation schedule, a
policy floor. In reality every additional suite is code to audit, tests to
maintain, negotiation states to reason about, and a downgrade surface to
defend. Rotation drills, floor-raising, and epoch overlap windows are
operational commitments — monitoring refusals, distinguishing attack from
skew from middlebox, and having a rehearsed answer when an algorithm must
be retired under pressure. Organisations pay that cost only when the risk
justifies it, which is why agility is usually built during a migration
rather than before one.

## So, when?

When the standards for hybrid handshakes are finished and implemented in
the major libraries, when HSM and platform support is unremarkable, when
middlebox behaviour on large flights is measured rather than feared, and
when the HNDL arithmetic makes waiting the more expensive option. That
process is visibly under way in the real ecosystem; it is measured in
years, not weekends. Aegis's contribution is only to make the trade-offs —
bytes, refusals, detection counts — concrete enough to argue about.
