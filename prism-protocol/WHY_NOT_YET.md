# Prism Protocol — Why Not Yet (and maybe why not ever, in this form)

> **RESEARCH TOY — do not use in production.** This document argues
> against deploying the thing this repository prototypes. If the
> argument ever stops being true, it should be rewritten with evidence,
> not deleted with enthusiasm.

Prism's pitch is real: no single provider should hold your whole
message or your whole metadata graph, and losing a provider shouldn't
lose the message. Secret-sharing across channels delivers that pitch
on paper. Here is why paper is where it stays for now.

## 1. Provider cooperation — and provider independence

Prism needs `n` channels that are (a) willing to carry opaque
bucket-sized blobs for pseudonymous senders, (b) reachable by both
parties, and (c) genuinely independent — different operators, clouds,
jurisdictions, and upstream networks. Each condition is hard; together
they are brutal:

- Providers have abuse, spam, CSAM-scanning, and legal obligations
  that opaque pseudonymous relaying directly conflicts with. A channel
  that cannot see content or recipient cannot moderate, rate-limit by
  identity, or comply with takedown orders, and most will simply
  refuse or ban the traffic pattern.
- "Independent" channels consolidate underneath: different brands on
  the same cloud, same CDN, same parent company, same jurisdiction.
  The user cannot audit this, the protocol cannot detect it, and fake
  diversity silently collapses the threshold (THREAT_MODEL.md).
- Bootstrapping: both parties need accounts/credentials on the same
  `n` channels, kept in sync as providers die, change terms, or get
  blocked. That account graph is itself metadata.

## 2. Latency and availability costs

Reconstruction waits for the k-th fastest of `n` channels, over
providers with wildly different latency and reliability. Tail latency
is set by other people's outages. Availability is a trade, not a win:
prism (3-of-5) survives 2 channel losses but falls to 3, where
replication survives 4; under independent loss the threshold scheme
can reconstruct *less* often than simpler designs, and the bench
results in this repo report those losses rather than hiding them.
Offline delivery, push notifications, and multi-device sync — solved,
boringly, by single-provider systems — become distributed-systems
problems across providers who owe you nothing.

Byte overhead is not subtle either: a 200-byte message is 1280 bytes
on the wire for prism (6.4×) and 2304 bytes for prism_wide (11.52×),
before transport overhead per channel, versus 256 bytes (1.28×) for a
single padded E2E copy. On metered connections and at provider scale,
someone pays that 6–12×, forever, for every message.

## 3. Operational complexity

Five channels means five integrations, five auth flows, five rate
limits, five failure modes, five sets of terms that can change
unilaterally — per platform, per app version. Debugging "message
didn't arrive" means correlating across providers without recreating
the centralised metadata you were avoiding. Client complexity is
attack surface: every channel credential stored on the device is a
thing malware can steal, and the pseudonym/channel mapping is a
metadata honeypot that single-channel E2E simply doesn't have.

## 4. Key management — the unsolved part

Prism as specified has no identity keys, no share authentication, no
forward secrecy, and no proactive share refresh. Adding them is not a
patch; it is the actual research project:

- Who authenticates shares, and how, without linking them?
- How do parties discover each other's channel sets/pseudonyms without
  a directory that becomes the metadata centre?
- How are shares refreshed so stolen-over-time shares expire, across
  providers who may not cooperate?
- What happens on device loss, key rotation, group membership change?

Single-channel E2E spent a decade answering these questions. Prism
inherits all of them and adds distribution on top.

## 5. Standardisation takes years — because it should

A deployable version needs a real specification process: formal
analysis of the metadata claims, verifiable secret sharing or
encrypt-then-share constructions, abuse-resistance design,
interoperability test vectors, and independent implementations.
That is years of work by people who do this professionally, followed
by the harder problem of convincing providers and users to adopt it.
This repository is a weekend-scale simulation that exists to make the
trade-offs measurable, not a draft standard (SPEC.md is explicitly
not an IETF document).

## 6. Honest comparison with what exists

- **Signal-style single-channel E2E** already gives content secrecy
  against the provider, forward secrecy, post-compromise security,
  sealed-sender metadata reduction, and a decade of audits and
  usability work — with 1× overhead and one integration. Its honest
  weakness is exactly prism's pitch: one provider sees connection
  metadata and is a single point of compulsion/blocking. Prism trades
  away forward secrecy, maturity, and simplicity to attack that one
  weakness, and only partially (global observers still correlate).
- **MLS (Messaging Layer Security)** solves group E2E key management
  as an actual IETF standard with formal analysis. Prism has no group
  story at all; threshold-sharing to a group multiplies every problem
  above.
- **TLS** protects a hop, not a message, and authenticates servers —
  a different layer. Prism would run *over* TLS-like channels, not
  replace them; comparing them as alternatives is a category error.
- **MCP-style single-channel tool/agent protocols** optimise for
  interoperability and capability discovery through one well-defined
  channel. Prism's multi-channel scattering is orthogonal and mostly
  antagonistic: it would complicate tool calling, streaming, and
  error handling for a metadata property agent protocols don't claim.
  If an agent message truly needs threshold distribution, prism-like
  sharing belongs underneath, as a transport experiment — not as a
  replacement protocol.

Where prism genuinely wins, in simulation: a single compromised or
compelled provider learns no content and no complete metadata tuple,
and censorship of one channel doesn't silence the conversation.
Where it loses today: overhead (6.4–11.52×), tail latency,
availability under targeted channel dropping, integrity/authentication
(absent), forward secrecy (absent), share-theft-over-time (unmitigated),
global traffic analysis (unmitigated), provider cooperation
(unobtained), and standardisation (unstarted).

## Bottom line

Prism is a good research toy and a measurable idea. It is not a
product, not a standard, and not safer than Signal for any real user
today — a user who needs protection now should use a mature E2E
messenger, and a researcher who wants to move prism forward should
start with share authentication, proactive refresh, and a metadata
analysis that survives a global observer. **RESEARCH TOY.**
