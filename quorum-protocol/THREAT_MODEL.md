# Quorum Protocol — Threat Model

> **RESEARCH TOY — do not use in production.** This threat model analyses
> a simulation and the design idea behind it. The toy implementation makes
> **no security claim**: approvals are modelled, not authenticated; there
> are no real threshold signatures or decryptions; the educational Shamir
> path has a dealer and a reconstruction moment. Nothing here should be
> read as "this code resists these attacks." At most: "a real threshold
> system, built properly, would change the shape of these attacks in the
> following ways — and would not change them in these other ways."

## 1. Assets and the one-sentence security goal

Assets: the ability to authorise an action (send, decrypt, execute), the
confidentiality of group-encrypted content, the availability of the
group's own legitimate actions, and metadata about who approved what,
when.

Goal, in one sentence: **no single device or person can act alone, and
the group can still act when some members are missing.** Every threat
below is a way one half of that sentence eats the other half. Raising *k*
strengthens the first half and weakens the second. There is no setting
that maximises both; choosing *k*/*n* is choosing which failure you
prefer.

## 2. Adversaries considered

- **External thief** — steals devices or share backups, one at a time,
  possibly over a long period (`device_theft` scenario).
- **Coercer** — compels members to approve (legal order, employer,
  physical threat, social pressure) (`coercion` scenario).
- **Colluding insiders** — members who voluntarily combine against the
  group's intent (`collusion` scenario).
- **Passive observer** — reads metadata: proposal timing, approver
  identities, response latencies, group size and threshold.
- **Disruptor** — cannot forge approvals but can prevent them: members
  refusing, going offline, or being made unavailable (`members_offline`,
  liveness/DoS).
- **The dealer / reconstructor** — in the toy, whoever splits or combines
  the secret. In a real DKG-based system this role should not exist; in
  this repository it does, and it is a total compromise point by
  construction.

Out of scope for the model (and therefore unmeasured, not absent):
endpoint malware that approves as the member, supply-chain compromise of
member devices, cryptographic breaks of underlying primitives, and the
large class of "the humans routed around the system" failures.

## 3. Collusion at or above k

If *k* members collude, the quorum approves whatever they want. This is
not an attack on the threshold scheme; it *is* the threshold scheme,
operating as specified. A threshold does not create trustworthiness, it
**relocates** trust from one party to any *k* of *n* parties, and bets
that *k* independent corruptions are harder than one.

That bet fails when members are not independent: same employer, same
household, same jurisdiction, same chat group where one persuasive person
can recruit the rest. Correlated members collapse the effective threshold
toward 1 while keeping all the latency and availability costs of *k*.
Choosing members who are genuinely independent — different organisations,
jurisdictions, incentives — matters more than choosing *k*, and is a
social problem no protocol solves.

Mitigations a real system might layer on (none in the toy): higher *k* for
higher-value actions (tiered thresholds), time delays with veto windows
so non-colluding members can object, transparency logs so collusion is at
least visible after the fact, and separation between proposing and
approving. Each mitigation costs availability or latency.

## 4. Coercion of k members

Coercion is collusion with the voluntariness removed. A coercer who can
compel *k* members — court orders in one jurisdiction, an employer who
employs the whole group, physical threats — gets a valid quorum, and the
result is cryptographically indistinguishable from a legitimate one.
Threshold schemes raise the *number* of people who must be coerced, which
is real protection against a lone extortionist and weak protection
against a state or an employer.

Worse, quorum membership is usually knowable: the coercer learns exactly
whose compliance to demand, and each member knows the others were also
approached, which can make resistance feel futile. Deniability features
(decoy shares, duress approvals that silently alarm) are research topics
with severe usability and safety trade-offs; the toy implements none and
this document recommends none. The honest statement is: **a quorum
resists unilateral action, including unilateral coerced action, and does
not resist coordinated coercion of a threshold-sized set.**

The `coercion` scenario models the counting consequence only: coerced
approvals count toward the attacker's total exactly like stolen shares.

## 5. Lost shares and the availability cliff

Lose `n − k` members and the group still functions. Lose one more and
**nothing** can ever be approved, decrypted, or recovered through the
protocol — the availability cliff. Unlike a password reset, there is no
help desk, because a help desk that could override the threshold would
be a single point of compromise and would negate the design.

Real loss is mundane: phones dropped in lakes, members who leave the
company, die, forget, or simply stop answering. Loss is also correlated
(a team dissolves, a family scatters). The `lost_shares` scenario exists
because quorum advocates quote compromise resistance and omit the cliff;
the benchmark reports both, under identical demand, so the omission is
harder to sustain.

Mitigations all reintroduce trust somewhere: backup shares (more copies
to steal), recovery guardians (a second, shadow quorum), lower *k*
(weaker compromise resistance), or escrow (a dealer by another name).
Section 9 returns to this; `WHY_NOT_YET.md` calls it the recovery
paradox.

## 6. Liveness and denial of service by refusal

A quorum needs *k* members to *act*. Any member can refuse, delay, or be
unreachable, and refusal is indistinguishable from absence. A minority of
`n − k + 1` refusers can block the group forever without breaking any
rule. This is a veto distributed to every sufficiently large minority —
sometimes a feature (a check on hasty action), often an outage.

Attackers exploit liveness without stealing anything: flood members with
proposals until they stop reading them (approval fatigue, then either
rubber-stamping — which quietly lowers the effective threshold to the
proposer — or ignoring, which blocks legitimate actions), time attacks
for holidays, or knock members offline. Expiry cuts both ways: short
expiry limits stolen-approval windows and guarantees that slow legitimate
quorums die; long expiry does the reverse.

The `members_offline` scenario models reduced approver availability; it
cannot model fatigue, which in real deployments may dominate.

## 7. Share theft accumulation

Against a single key, theft is binary: one success, total compromise.
Against a quorum without refresh, theft is **cumulative**: steal one
share this year, another next year, and the attacker silently approaches
*k* while the group believes itself safe. Each individual theft may be
undetected (a copied backup leaves the original in place), so the group
gets no signal to rotate.

This is the strongest argument for **proactive share refresh**: re-deal
shares every epoch so shares from different epochs do not combine, forcing
the attacker to steal *k* shares within one epoch. It is also an
operational treadmill — every member must participate in every refresh,
forever, and a member who misses refreshes becomes either a liveness
problem or a reason to lower the bar. The toy has no refresh; the
`device_theft` scenario therefore models accumulation within a single,
never-refreshed epoch, which is the pessimistic and, for most real
deployments that skip refresh ceremonies, realistic case.

Theft also includes theft of the *approval capability* rather than the
share: malware or a stolen unlocked phone that approves as the member.
Counting shares understates this; the model counts it as a stolen share
and moves on, which readers should note as a simplification.

## 8. Dealer trust: toy versus DKG

The educational Shamir path has a dealer who knows the secret and a
reconstruction path where *k* shares assemble it. Compromise either moment
and the threshold was theatre. This repository labels that path as a toy
path wherever it appears, and this threat model lists the dealer as a
total-compromise adversary (Section 2) rather than assuming them honest.

A real system uses distributed key generation so the secret never exists,
plus verifiable secret sharing so a malicious participant cannot deal
inconsistent shares, plus identifiable abort so sabotage is attributable.
Even then, DKG ceremonies are among the most error-prone operations in
applied cryptography: randomness failures, transcript mishandling, and
participant confusion have real-world histories. "Use DKG" moves trust
from a person to a protocol plus its implementation plus its ceremony;
it does not delete trust.

## 9. Recovery

Recovery is where threshold designs go to be honest or to be bypassed.
If *k* shares are irretrievably lost, the group's assets/actions are
gone — that is the security property, experienced from the inside as a
catastrophe. Every recovery mechanism is a pre-committed exception to the
threshold:

- **Backup shares** increase the theft surface (Section 7).
- **Recovery guardians** are a second quorum with its own collusion,
  coercion, and loss profile, usually less carefully chosen than the
  first.
- **Escrow / dealer-held copy** reintroduces the single point of
  compromise the quorum existed to remove.
- **Social recovery** (friends vouching) substitutes identity judgement
  for cryptography and inherits phishing and impersonation risk.

A defensible design states its recovery story in the same document as its
threshold, with the same prominence. A design whose recovery story is
"members must not lose shares" has a recovery story; it is just a bad
one, and users will invent a worse one (shared screenshots of shares)
under pressure.

## 10. Metadata: who approved when

Even if action contents are confidential, the workflow leaks: group size
and threshold, proposal frequency and timing, which members approve
quickly, who never approves, who is awake in which timezone, when the
group is stressed (bursts of proposals, fast approvals). For a journalist
source-protection group or a dissident treasury, metadata may be the
sensitive asset. Threshold approval can leak *more* metadata than a
single key, because *k* people must visibly act.

Mitigations (mix networks, padding, cover traffic, threshold signatures
that hide which *k* signed) exist at various maturity levels; the toy
implements none, and the benchmark's latency/approval metrics are, from
an observer's viewpoint, a metadata summary. Any real deployment should
assume the approval graph is visible to whoever operates the transport,
unless specifically engineered otherwise.

## 11. Scenario map

| Scenario | Threat exercised | Expected shape (model, not promise) |
|---|---|---|
| `normal` | None | Quorums pay latency; availability near single-key |
| `device_theft` | Theft accumulation | Single falls at 1 share; quorums hold below *k* |
| `lost_shares` | Availability cliff | Availability collapses once available < *k* |
| `coercion` | Coerced approvals | Same counting as theft; indistinguishability unmodelled |
| `members_offline` | Liveness / refusal | Blocked rate rises; expiry kills slow quorums |
| `collusion` | Insider threshold | At >= *k* colluders, compromise is total and valid |

## 12. Residual risks and non-claims

- The toy authenticates nobody. Any caller can approve as any member.
- Correlated members, approval fatigue, endpoint compromise, and
  metadata analysis are discussed but not measured.
- No refresh, rotation, or revocation is implemented; accumulation and
  ex-member shares are therefore unmitigated in the model.
- Numbers from the benchmark describe the model's assumptions. Quoting
  them as real-world compromise probabilities would be fabrication, and
  the tooling refuses to produce numbers at all when the core is absent
  for the same reason.
