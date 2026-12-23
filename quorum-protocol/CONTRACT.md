# Quorum Protocol — binding slice contract

> **RESEARCH TOY — do not use in production.** Threshold communication
> simulation. No real threshold signatures, no real key material, no security
> claim. Shamir sharing over a prime field is implemented for education;
> approval workflow is modelled, not authenticated.

Idea: messages/actions are valid only with k-of-n approvals. No single
device or person can send, decrypt, or authorise alone. Distributed key
generation is modelled conceptually (shares dealt, secret never assembled
except in the toy reconstruction path, clearly labelled).

## Slice A — core (`quorum/`, `tests/test_core.py`)
Python stdlib only.
- `quorum/shamir.py`: `split(secret:int, k:int, n:int, rng) -> list[tuple[int,int]]`,
  `combine(shares) -> int`, prime field, validation (1<=k<=n, distinct x,
  secret in field). Any k shares reconstruct; k-1 must not (test with
  wrong-secret check across subsets).
- `quorum/workflow.py`: `QuorumGroup(members, k)`, `Proposal(id, action)`,
  `approve(member, proposal_id)`, `status(proposal_id)` in
  {pending, approved, expired}, duplicate approval rejected, non-member
  rejected, expiry by ticks (`advance(ticks)`), `can_execute` only at >=k
  distinct approvals. Single member can never execute when k>1.
- `quorum/sim.py`: `run_simulation(policy, scenario, seed=42) -> dict` and
  `run_benchmark(seeds=(42,43,44,45,46)) -> dict` shaped
  `{scenario: {policy: metrics}}`.
  Policies: `single`, `quorum-2-of-3`, `quorum-3-of-5`, `quorum-4-of-7`.
  Scenarios: `normal`, `device_theft`, `lost_shares`, `coercion`,
  `members_offline`, `collusion`.
  Metrics (floats): `availability`, `compromise_rate`,
  `mean_latency_ticks`, `approvals_mean`, `blocked_rate`.
  Deterministic per seed; identical demand trace across policies.
  Attack model: theft/coercion/collusion give attacker some shares;
  compromise only if attacker shares >= k (single: >=1). Lost/offline
  members reduce available approvers; availability falls if available < k.
  Latency grows with approvals gathered.
- Tests cover shamir roundtrip/subsets, workflow rules, sim determinism,
  compromise thresholds, availability cliff.

## Slice B — SPEC / threat model / bench / CLI
- `SPEC.md` RFC-style, explicitly not IETF: roles, share dealing (DKG
  concept), proposal/approval flow, threshold decryption/signing concept,
  expiry, revocation/rotation of shares, measurement rules, honest limits.
  RESEARCH TOY banner at top.
- `THREAT_MODEL.md`: collusion >=k, coercion of k members, lost shares
  (availability cliff), liveness/DoS by refusal, share theft accumulation,
  dealer trust in toy vs DKG, metadata (who approved when), recovery.
- `WHY_NOT_YET.md`: why threshold-everything is not default: UX friction,
  recovery paradox, standardisation/interop years, latency, legal/social
  coercion surface, key ceremony cost. Compare single-key, multisig,
  passkeys/WebAuthn, MCP-style tool approval (one operator approves).
- `bench/bench.py`: imports `quorum.sim.run_benchmark`; if core absent,
  exits 2 refusing to fabricate. Writes `bench/results.json` only when run
  with `--write`; default prints JSON.
- `bin/quorum` executable: `demo|bench|sim`, exit 0/2/1, bench refuses
  without core. `sim` prints one scenario table.
- `tests/test_bench_cli.py`: refusal paths / CLI shape, tolerant of core
  absence (skip where needed).

## Slice C — demo (`web/`, root `index.html` redirect exists)
- Zero external resources, labelled in-browser simulation, RESEARCH TOY
  banner, loading state, keyboard + prefers-reduced-motion.
- Visual: n member nodes around a proposal; click/press approve, members
  light up, quorum ring fills k-of-n, execute unlocks only at k.
  Controls: k/n selector (2-of-3, 3-of-5, 4-of-7, single), attacker steals
  a share, member goes offline/loses share, coercion toggle, reset.
  Counters/status in words (never colour alone): approvals, attacker
  shares, can-execute, compromised yes/no, blocked reason.
- Demo mirrors rules qualitatively; benchmark numbers authoritative.

## Integration (coordinator)
Real benchmark into README with honest losses, screenshots/GIF from demo,
fresh-clone tests, CI green (3.10+3.12), Pages 200, exec-bit check.
