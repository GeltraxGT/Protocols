# Why Threshold-Everything Is Not the Default (Yet)

> **RESEARCH TOY — do not use in production.** This essay accompanies a
> simulation. It makes **no security claim** for the toy in this
> repository, which has no real threshold signatures, no authenticated
> approvals, and no production key material. The argument below is about
> why real, well-built threshold schemes — which exist and work in
> specific niches — have not become the default way ordinary software
> authorises actions.

Threshold approval is one of those ideas that sounds obviously correct in
a design review. No single device or person can act alone. Steal one
phone, get nothing. Coerce one person, get nothing. Lose one share,
carry on. Then the idea meets calendars, support tickets, standards
committees, and human attention, and it retreats to the niches where the
stakes justify it: root key ceremonies, high-value custody, some
multisignature treasuries. This document explains the retreat, because a
benchmark that only shows compromise resistance is advertising, not
measurement.

## 1. UX friction is not a detail; it is the product

Every quorum action asks *k* humans to notice, understand, and approve.
Each of those verbs fails independently. Notifications are missed.
Context is missing ("approve what, exactly?"). The proposer is waiting,
possibly urgently, possibly at 3 a.m. in someone else's timezone.

The failure mode is not merely slowness. It is **approval fatigue**:
members who are asked often start approving without reading, at which
point the effective threshold collapses to whoever proposes, while the
group keeps paying the latency and availability costs of *k*. A quorum
that rubber-stamps is worse than an honest single key, because it
manufactures confidence it has not earned. Any honest deployment must
budget proposals like a scarce resource — which means threshold approval
fits rare, high-value actions and fits everyday messaging or routine
operations badly.

Latency compounds this. The benchmark's `mean_latency_ticks` grows with
approvals gathered under idealised conditions; real latency is
heavy-tailed human time, correlated across members (nights, weekends,
flights, incidents — note that incidents are exactly when urgent
approvals are needed and exactly when members are busiest).

## 2. The recovery paradox

The property that makes a quorum secure — no one can override it — is the
property that makes it unforgiving. Lose enough shares and the asset or
capability is gone, permanently, with no support escalation. Users do not
accept this, and arguably should not: for most people, the expected loss
from locking themselves out exceeds the expected loss from a single-key
compromise that a provider might detect, freeze, or reverse.

Every recovery mechanism reintroduces a trusted party or a second quorum
(backup shares, guardians, escrow, social recovery), each with its own
collusion, coercion, and phishing surface — usually designed later,
tested less, and chosen under less scrutiny than the primary threshold.
The system is then exactly as strong as its recovery path, and the
recovery path is where attackers go. This is the recovery paradox:
**threshold security is only real if you accept threshold loss, and
almost nobody can accept threshold loss for everyday assets.**

Custodians and treasuries can accept it, with ceremonies and insurance
and lawyers. A messaging app's users cannot. That difference, more than
any cryptographic limitation, explains where quorums live today.

## 3. Standardisation and interoperability take years

A threshold scheme is not a library call; it is a multi-party protocol
with rounds of messages, abort handling, share refresh, and versioning
across independently developed implementations. Getting that specified,
reviewed, test-vectored, and interoperable is measured in years.
Threshold signature standardisation efforts (for example FROST) have
been in progress for years precisely because the details — nonce
generation, rogue-key attacks, identifiable abort, refresh — are where
real systems break.

Meanwhile the alternatives ship on rails that already exist. Passkeys/
WebAuthn are in every platform. Multisig is native to several blockchains.
Single-key signing is in every HSM and KMS. A product team choosing a
threshold scheme today is choosing to be its own standards body, its own
auditor-finder, and its own interoperability lab. Some teams should.
Most rationally decline.

## 4. Key ceremonies and operational cost

A quorum has a lifecycle, and every stage is a ceremony: DKG at setup,
member addition and removal, share refresh every epoch, device
replacement, dissolution. Each ceremony needs the right people, in the
right state of attention, following a procedure whose failure modes are
silent (a badly generated share looks exactly like a good one until the
day it does not combine, or combines for the attacker).

Organisations already struggle to run single-key ceremonies well.
Multiplying participants multiplies scheduling, training, and the chance
that a departing member's share was never actually revoked — and
revocation without refresh is a policy statement, not a cryptographic
fact (see `SPEC.md` Section 9). The operational cost is not a one-time
setup fee; proactive refresh makes it rent, due forever.

## 5. The coercion and collusion surface grows socially

A quorum distributes power, and also distributes targets. Membership is
usually knowable, so a coercer knows whose compliance to demand; *k*
people must resist instead of one, but each of them knows the others are
being pressured too. Within organisations, "independent" members often
share an employer, a manager, and a jurisdiction, so the effective
threshold against an insider or legal compulsion may be far below the
nominal *k*.

None of this makes quorums useless against coercion — forcing an attacker
to compel several people in possibly several jurisdictions is a real
raise in cost. It does mean the naive claim "coercion-proof" is false,
and the social design of the member set matters more than the arithmetic
of *k* and *n*.

## 6. Comparison with the incumbents

| Approach | Who can act alone? | Loss story | Latency / UX | Maturity |
|---|---|---|---|---|
| Single key | The key holder (or thief) | Provider reset, backup, or total loss | Instant, familiar | Universal |
| Multisig (on-chain) | Nobody below *m*-of-*n* | Same cliff; recovery via more keys | Minutes–days, wallet UX | Mature in crypto niches |
| Passkeys / WebAuthn | The device holder, hardware-backed | Platform sync / account recovery | Seconds, phishing-resistant | Shipping everywhere |
| MCP-style tool approval | One operator approves agent actions | Operator account recovery | Seconds, one human in loop | Emerging, single-operator |
| Threshold (this toy's idea) | Nobody below *k*-of-*n* | The cliff; recovery reintroduces trust | *k* humans, heavy-tailed | Niche, standardising |

### Single-key

One key, one holder, instant action, well-understood failure: steal the
key, become the holder. For low-value, high-frequency, reversible
actions, single-key plus monitoring, limits, and reversibility beats a
quorum on every axis except unilateral compromise. Most of the world's
software runs here, not from ignorance but from arithmetic.

### Multisig

Multisignature wallets are the quorum idea's most successful deployment,
because the assets are bearer-like, irreversible, and valuable enough to
justify ceremony — exactly the niche conditions. Even there, lost keys
and signer unavailability are a steady source of locked funds, and UX
remains specialist-grade. Multisig proves the idea works where the
stakes pay for it; it also proves the cost is real.

### Passkeys / WebAuthn

Passkeys attack a different part of the problem: phishing-resistant,
hardware-backed, single-operator authentication with platform-managed
sync and recovery. They do not distribute authority — one person with
their devices can still act alone, and can still be coerced alone — but
they remove whole classes of credential theft at near-zero UX cost.
For "prove it's me," passkeys are winning because they respect the
recovery paradox instead of fighting it.

### MCP-style tool approval (one operator)

Agent tooling increasingly puts a human approval step before consequential
tool calls: one operator sees the proposed action and approves or denies.
This is a quorum of 1-of-1 with good UX — the "single" baseline with a
confirmation dialog. It inherits single-operator risks (fatigue,
rubber-stamping, coerced or compromised operator) and gains speed and
clarity. The interesting open question is whether high-value agent
actions graduate to genuine *k*-of-*n* approval — multiple operators, or
operator plus policy engine plus hardware key — or whether fatigue and
latency keep approval at one human forever. This toy's benchmark is a
small, honest instrument for that question: it prices the quorum in
latency and availability against the compromise resistance it buys.

## 7. Where threshold approval already earns its keep

- Root and intermediate CA key ceremonies, where actions are rare and
  catastrophic if unilateral.
- High-value custody and treasuries, where irreversibility justifies
  ceremony and the cliff is insured, lawyered, and rehearsed.
- Break-glass access, where *k*-of-*n* is precisely the point and latency
  is acceptable because the alternative is "never."
- Small, genuinely independent groups (different organisations or
  jurisdictions) protecting a shared asset none of them should control
  alone.

The pattern: rare actions, high stakes, independent members, rehearsed
recovery, accepted loss. Remove any two and the quorum usually loses to
a well-run single key with monitoring and reversibility.

## 8. What would have to change

- Finished standards with test vectors and multiple interoperable,
  audited implementations, so product teams are not protocol authors.
- Refresh, rotation, and revocation as boring, automated, rehearsed
  operations rather than ceremonies.
- Approval UX that conveys action context well enough to resist fatigue,
  with proposal budgets treated as a security parameter.
- Recovery designs whose trust assumptions are stated as prominently as
  the threshold itself, and measured under the same scenarios.
- Member-independence guidance treated as part of the protocol, not an
  afterthought.

Until then, threshold-everything remains a good idea in search of its
operating conditions. This repository's contribution is deliberately
modest: a model, a threat model, and a benchmark that reports the losses
next to the wins, so the next design discussion starts from numbers
instead of slogans.
