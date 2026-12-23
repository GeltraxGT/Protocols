# Prism Protocol — Specification

> **RESEARCH TOY — do not use in production.** This document specifies a
> research prototype. It has had no security audit, no formal analysis,
> and no interoperability testing. Nothing here is safe to deploy.

```
Title:        Prism Protocol: Split-Spectrum Secret-Shared Messaging
Status:       Experimental research toy. NOT a standard.
Author:       GeltraxGT
Version:      0 (matches CONTRACT.md; no wire compatibility is promised)
```

This document is written in the style of an RFC for readability only.
**It is not an IETF document, was not submitted to the IETF, has no RFC
number, and implies no endorsement by any standards body.** Where this
spec and `CONTRACT.md` disagree, `CONTRACT.md` is binding for this
repository; where this spec describes behaviour the code does not
implement, it says so explicitly.

## Abstract

Prism splits one message into `n` shares using Shamir secret sharing
over GF(2^8), sends each share over a different channel (provider,
transport, or path), and lets the receiver reconstruct from any `k` of
the `n` shares. Fewer than `k` shares reveal nothing about the padded
message bytes (information-theoretically, for the Shamir core; see
§9 and THREAT_MODEL.md for exactly what still leaks). No single channel
carries the whole message, and shares carry rotating pseudonyms with
no recipient field, so no single channel observer obtains the complete
sender + recipient + timing tuple. Prism is a *distribution* layer: it
does not by itself provide authentication, integrity, forward secrecy,
or endpoint security.

## 1. Terminology

The key words MUST, MUST NOT, SHOULD, and MAY are used in their plain
English sense here (this is not an IETF document, so RFC 2119 does not
apply by reference; the intent is the same).

- **Channel**: an independent delivery path — a distinct provider,
  transport, or network path. Independence is an assumption, not a
  property the protocol can check (§8, THREAT_MODEL.md).
- **Share**: one `(index, threshold, data)` triple (§4).
- **k / threshold**: minimum shares needed to reconstruct.
- **n**: total shares produced. `1 <= k <= n <= 255`.
- **Epoch**: a rotation period after which channel selection and
  pseudonyms change (§7).
- **Bucket**: a padded length class (§5).

## 2. Design goals and non-goals

Goals:

1. A single compromised or curious channel learns nothing about the
   message content and does not obtain complete routing metadata.
2. Loss of up to `n - k` channels does not prevent reconstruction.
3. Share length reveals only a coarse size bucket, not exact length.

Non-goals (explicitly not provided by this prototype):

- Authentication of sender or shares; integrity of reconstruction.
- Forward secrecy, post-compromise security, or deniability.
- Protection against a global passive adversary correlating timing
  across all channels.
- Protection of endpoints, or of a receiver who collects `k` shares.
- Spam/abuse resistance, rate limiting, or provider policy compliance.

## 3. Overview of operation

1. Sender pads the message to a bucket (§5).
2. Sender Shamir-splits the padded bytes into `n` shares, threshold
   `k` (§4, §6).
3. Sender selects `n` channels for the current epoch (§7) and sends
   one share per channel, addressed by a rotating pseudonym, with no
   recipient identifier on the share.
4. Receiver collects shares until it holds at least `k` distinct,
   well-formed shares, then reconstructs (§6) and unpads (§5).
5. If fewer than `k` shares arrive, reconstruction MUST fail loudly;
   there is no partial plaintext.

## 4. Share format

A share is the triple:

| Field       | Type  | Meaning                                             |
|-------------|-------|-----------------------------------------------------|
| `index`     | int   | x-coordinate, `1..n`. Index `0` is forbidden: x=0 is the secret itself. |
| `threshold` | int   | `k`, the reconstruction threshold for this split.   |
| `data`      | bytes | One y-value per padded message byte; length equals the bucket size. All shares of one split have equal length. |

Properties and requirements:

- Shares are produced per byte independently: for each padded byte
  `s`, choose a random polynomial over GF(2^8) of degree `k-1` with
  constant term `s`; share `i` carries the polynomial evaluated at
  `x = index`. Arithmetic uses the irreducible polynomial `0x11b`
  (the AES field).
- Coefficients MUST come from a CSPRNG (`secrets` in the reference
  core) and MUST be fresh for every split. Reusing coefficients or
  shares across messages destroys the secrecy argument
  (THREAT_MODEL.md, pitfalls).
- There is **no version field, no message identifier, no MAC, and no
  sender/recipient field** in the core share format. That absence is
  deliberate for metadata minimisation, but it also means shares from
  different splits are indistinguishable by format alone: mixing
  shares from two splits of the same bucket size silently produces
  garbage (§10). A real design would need an unlinkable split
  identifier and share authentication; this toy has neither.
- Serialisation to bytes for transport is out of scope for the core;
  any encoding MUST preserve index and threshold exactly and MUST NOT
  add routing metadata beyond what §8 allows.

## 5. Padding and length buckets

Before splitting, the message is framed and padded:

1. Prepend a 4-byte big-endian length prefix (the true message
   length).
2. Pad to the smallest bucket in `(64, 256, 1024, 4096)` that fits
   `4 + len(message)`; larger messages pad to the next multiple of
   4096.
3. Every share's `data` is exactly the bucket size, so an observer of
   one share (or all shares) learns the bucket, not the exact length.

Consequences, stated honestly:

- Length leakage is reduced, not eliminated: a 30-byte message and a
  60-byte message are indistinguishable (both bucket 64, overhead
  ratio 64/30 ≈ 2.13 vs 64/60 ≈ 1.07 before multiplying by `n`), but
  a 60-byte and a 300-byte message are in different buckets.
- Above 4096 bytes, length leaks to within a 4096-byte window.
- Unpadding MUST validate the length prefix against the bucket size
  and reject inconsistent values rather than truncating silently.
- Padding bytes may be zero or random; they are inside the secret
  sharing, so their value is not observable from fewer than `k`
  shares either way. Random padding is preferred so that a
  reconstructed-then-re-split message does not produce recognisable
  structure, but it is not load-bearing for secrecy.

## 6. Reconstruction

- Given at least `k` shares with distinct indices, equal `data`
  lengths, and equal thresholds, reconstruct each padded byte by
  Lagrange interpolation at `x = 0` over GF(2^8), then unpad (§5).
- Reconstruction MUST raise an error (not return partial or guessed
  plaintext) on: fewer than `threshold` shares; duplicate indices;
  index `0`; mismatched share lengths; mismatched thresholds.
- Extra shares beyond `k` MAY be supplied; a correct implementation
  either uses any `k` of them or verifies consistency. This toy does
  not authenticate shares, so a corrupted or substituted share among
  the chosen `k` silently corrupts the output (§10). Deployments
  would need encrypt-then-share with an AEAD key split alongside, or
  verifiable secret sharing — neither is implemented here.
- `k = 1` degenerates to replication: every share is the padded
  message. `k = n` tolerates zero loss. Both are legal parameter
  values and both defeat the point in opposite directions; the
  simulated policies use `k=3, n=5` (`prism`) and `k=5, n=9`
  (`prism_wide`).

## 7. Channel selection and rotation

- `rotate_channels(pool_size, n, epoch, seed)` deterministically
  selects `n` distinct channels from a pool, changing with `epoch`.
  Determinism lets sender and receiver agree on the channel set for an
  epoch without a coordination message that would itself leak
  metadata.
- Rotation limits how long any one channel observes a given sender's
  shares and spreads load, but it does **not** refresh shares:
  shares from an old epoch remain valid for their message forever
  (proactive secret sharing / share refresh is NOT implemented; see
  THREAT_MODEL.md).
- Epoch length is a trade-off: short epochs churn connections and
  pseudonyms (cost, and more chances to misconfigure); long epochs
  let an observer accumulate shares and timing history.
- Channel independence cannot be verified by the protocol. Five
  "channels" that share one cloud provider, one legal jurisdiction,
  or one upstream network are one channel for threat purposes.

## 8. Metadata minimisation

- A share carries a rotating pseudonym and no recipient identifier.
  A single channel observer sees: a pseudonym, a bucket-sized blob,
  a timestamp, and the channel it arrived on. It does not see the
  recipient, the other shares, or the message.
- Contrast policies in the simulator: `single_e2e` and `replicated`
  carry a full routing header (sender + recipient + timing) on the
  single copy / every copy, so one observer obtains the complete
  tuple (`metadata_exposure = 1.0` under observation).
- What minimisation does NOT hide: that *someone* sent a bucket-sized
  blob at a given time on a given channel; correlations across
  channels by timing and bucket size; the receiver's act of collecting
  shares from `k` channels, which is itself observable to a
  sufficiently broad adversary (THREAT_MODEL.md, traffic analysis).

## 9. Security considerations (summary)

Full analysis in THREAT_MODEL.md. In brief: fewer than `k` shares give
zero information about the padded bytes *if* coefficients are uniform
and fresh — this is the one strong, information-theoretic claim, and
it covers content only, not bucket, timing, existence, or channel
identity. `k` or more colluding channels, a compromised endpoint, or
accumulated share theft over time each break the system completely.
There is no integrity or authentication. **RESEARCH TOY.**

## 10. Failure modes

| Failure | Behaviour | Notes |
|---------|-----------|-------|
| Fewer than `k` shares arrive | Reconstruction error; no plaintext | Availability cost of thresholding; `n-k` losses tolerated |
| Duplicate index | Error | Same share delivered twice must not count twice |
| Index 0 share | Error | x=0 would be the secret; accepting it is a critical bug |
| Mismatched lengths/thresholds | Error | Indicates mixed splits or corruption |
| Corrupted/substituted share | **Silent garbage output** | No MAC/VSS in this toy; worst failure mode |
| Shares mixed across splits (same bucket) | **Silent garbage output** | No split identifier in format |
| Invalid length prefix on unpad | Error | Catches some, not all, corruption |
| `k` channels collude/compromised | Full message + metadata | By design threshold; see threat model |
| Channel pool not actually independent | Silent loss of all guarantees | Operational, undetectable in-protocol |
| RNG failure / coefficient reuse | Silent loss of secrecy | Pitfalls in THREAT_MODEL.md |

## 11. Parameters

- Simulated policies: `prism` (k=3, n=5), `prism_wide` (k=5, n=9),
  `single_e2e` (1 channel, full ciphertext), `replicated` (full copy
  on 5 channels). See `bench/bench.py` for measured overheads; for a
  200-byte message (bucket 256) prism sends 5×256 = 1280 bytes
  (6.4× overhead) and prism_wide 9×256 = 2304 bytes (11.52×), versus
  256 bytes (1.28×) for single_e2e. That cost is the price of the
  threshold property and is reported, not hidden.
- Choosing `k` trades compromise resistance (higher `k`) against
  availability and latency (need `k` channels to deliver; latency is
  set by the k-th fastest share). There is no universally right `k`.

## 12. Versioning and compatibility

No version negotiation exists. Any change to field, bucket set, share
format, or rotation function is a breaking change. A production design
would need versioned shares and a downgrade-resistant handshake; both
are out of scope for this toy, and their absence is one reason it must
not be deployed (WHY_NOT_YET.md).
