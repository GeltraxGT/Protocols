# Aegis Protocol — Specification Sketch

> **RESEARCH TOY — simulation only. Not cryptography. Do not use in production.**
> Sizes/costs for X25519 / ML-KEM / ML-DSA etc. are *modelled* from public
> known figures, clearly labelled. No real post-quantum implementation is
> claimed or shipped.

Status: informal research sketch, written in an RFC-like style for readability.
**This is not an IETF document, not an RFC, not a standard, and has had no
IETF review, no formal analysis, and no independent security audit.** Nothing
here should be implemented as a real security protocol.

## 1. Purpose and non-purpose

Aegis is a *simulation* of ideas that real handshake protocols combine:
cipher-suite negotiation, hybrid classical + post-quantum key establishment
(as a concept), downgrade protection, algorithm agility, rotating suite
schedules, and transcript binding. It exists to make the *costs and failure
modes* of those ideas measurable in a toy model — handshake bytes, refusal
behaviour, attack detection counts — not to protect any real traffic.

Non-purposes: confidentiality, authentication, forward secrecy, or
interoperability with TLS or any other real protocol. The simulation performs
no real key exchange; modelled byte counts stand in for real messages.

The key words MUST / MUST NOT / SHOULD below describe the simulation's own
rules (what the toy model enforces and what its tests assert), not
requirements for any real deployment.

## 2. Terminology

- **Suite**: a named bundle of algorithm choices — classical KEM/key-share,
  optional post-quantum KEM, signature scheme, AEAD — plus *modelled*
  key-share/ciphertext/signature byte sizes and a *modelled* compute cost.
- **Policy**: a local rule that sets a floor below which negotiation must
  refuse rather than silently fall back.
- **Transcript**: the canonical encoding of the handshake messages each peer
  believes it sent and received.
- **Epoch**: a coarse time/step counter used by the rotating suite schedule.
- **Modelled**: a figure taken from public known sizes (see §7) and used as
  an accounting input. Modelled figures are not measurements of this code.

## 3. Modules

### 3.1 Suite registry

The registry is the single source of truth for suites. Each entry records:
name, classical KEM, post-quantum KEM (or none), signature, AEAD, modelled
key-share / ciphertext / signature bytes, modelled handshake compute cost, a
security-level label, and a `quantum_resistant` flag (a modelling label, not
a proof). Adding a suite MUST be a registry entry, not a code branch —
that is the agility point of the exercise.

### 3.2 Negotiation

`negotiate(client_suites, server_suites, policy)` returns the chosen suite or
a refusal with a human-readable reason. Policies:

| Policy | Meaning in the model |
|---|---|
| `prefer_strongest` | Pick the strongest mutually supported suite. |
| `prefer_hybrid` | Prefer hybrid classical+PQ suites over either alone. |
| `pq_required` | Refuse any outcome without a post-quantum component. |
| `interop` | Allow classical-only outcomes for compatibility. |

Negotiation MUST never silently fall below the policy floor: if the best
mutual suite is below the floor, the result is a refusal naming the reason,
not a quiet downgrade. Refusals are first-class outcomes and are counted in
benchmarks, never hidden.

### 3.3 Hybrid KEM combiner (concept only)

In a real hybrid design, the session secret is derived from *both* the
classical shared secret and the post-quantum shared secret, so that breaking
one component alone does not break the session. Aegis models this only as
accounting: a hybrid suite pays the modelled bytes of both components and is
labelled quantum-resistant in the model. **No combiner is implemented, no
shared secret is computed, and no security claim follows from the label.**
Real combiners are a subtle, actively standardised area; this sketch
deliberately does not specify one.

### 3.4 Transcript binding

`transcript_hash(messages)` is SHA-256 over a canonical encoding of the
handshake messages. `verify_transcript(client_view, server_view)` compares
the two peers' views: if an attacker altered a message in flight (for
example stripping strong suites from the ClientHello), the views differ and
the mismatch is detected. In the model, transcript binding plus a policy
floor turns a downgrade attempt into a detection/refusal. An ablation flag
disables binding so the benchmark can show the same attack succeeding —
counted, never hidden. (SHA-256 here hashes toy message encodings for
tamper-evidence in the simulation; it is not a MAC and authenticates nobody.)

### 3.5 Rotation and algorithm agility

`suite_for_epoch(epoch, schedule)` rotates the preferred suite on a schedule:
an agility drill, simulating the day an algorithm must be retired quickly.
Peers on adjacent epochs still negotiate (an overlap window), because real
fleets never upgrade atomically. Peers too far apart refuse, with the skew
named as the reason. Rotation therefore trades a small, visible refusal rate
for the ability to move — the benchmark reports both sides of that trade.

### 3.6 Policy floors

A policy floor is the weakest outcome a peer will accept. Floors are what
make downgrade protection more than detection: even if a weak suite is the
only mutual option, a peer whose floor excludes it refuses. Floors MUST be
explicit configuration, never inferred from what the other peer offered —
otherwise the attacker chooses your floor by editing the offer.

### 3.7 Harvest-now-decrypt-later (HNDL) model

`hndl_risk(suite, secrecy_years, quantum_year)` estimates exposed years for
recorded traffic: classical-only traffic recorded today is exposed in the
model if a cryptographically relevant quantum computer arrives before the
secrecy lifetime expires; hybrid/PQ suites are not exposed in the model.
This is arithmetic on assumptions (`quantum_year` is an input, not a
prediction), useful for comparing suites, useless for forecasting.

## 4. Wire sketch (illustrative, not a wire format)

The simulation does not serialise real bytes. The sketch below shows the
*shape* of the modelled exchange and where the modelled bytes are spent:

```
Client                                             Server
------                                             ------
ClientHello:
  offered suites [ids...]
  key shares: classical share (modelled 32 B for X25519)
              + PQ encapsulation key if hybrid/PQ
              (modelled 1184 B ML-KEM-768 / 1568 B ML-KEM-1024)
  epoch
        ------------------------------------------>
                                          ServerHello:
                                            chosen suite (or refusal + reason)
                                            key share: classical (modelled 32 B)
                                              + PQ ciphertext if hybrid/PQ
                                              (modelled 1088 B / 1568 B)
                                            signature (modelled 64 B Ed25519
                                              or 3309 B ML-DSA-65)
                                            transcript hash
        <------------------------------------------
Client verifies transcript hash against its own view;
mismatch or below-floor suite => abort with reason.
```

Flights in the model: one client flight, one server flight, then modelled
application data. There is no 0-RTT, no resumption, no certificate chain, no
key schedule — all omitted deliberately and listed as limits in §8.

## 5. Downgrade protection (in the model)

Three mechanisms compose, and the benchmark ablates them separately:

1. **Policy floor** — weak outcomes are refused outright (§3.6).
2. **Transcript binding** — tampering with the offered-suite list is
   detected because client and server views diverge (§3.4).
3. **Refusal with reason** — failure is explicit and countable, so an
   operator can distinguish "attack or middlebox" from "old peer".

With binding disabled (ablation) and a permissive floor, suite stripping
succeeds in the model. That negative result is part of the deliverable: it
shows which mechanism carries which part of the protection.

## 6. Epoch skew

Adjacent epochs negotiate inside the overlap window; larger skew refuses.
Skew refusals are an availability cost of agility and are reported as such,
not treated as attacks. Clock/epoch disagreement in a real deployment would
need its own authenticated time story, which Aegis does not provide.

## 7. Suite registry (modelled figures)

All byte figures below are **modelled from public known figures** — the
well-known encoded sizes of the named algorithms — not measured from any
implementation in this repository. Signature choice per suite is a modelling
assumption, labelled as such.

| Suite | Classical | Post-quantum | Signature (modelled) | Modelled key-share / ciphertext bytes | Quantum-resistant (model label) |
|---|---|---|---|---|---|
| `tls13-x25519` (baseline model) | X25519, 32 B share | none | Ed25519, 64 B sig | 32 B client share, 32 B server share | No |
| `aegis-hybrid-768` | X25519, 32 B share | ML-KEM-768, 1184 B encapsulation key, 1088 B ciphertext | ML-DSA-65, 3309 B sig, 1952 B public key (modelled assumption) | 32 + 1184 B client, 32 + 1088 B server | Yes (model) |
| `aegis-hybrid-1024` | X25519, 32 B share | ML-KEM-1024, 1568 B encapsulation key, 1568 B ciphertext | ML-DSA-65, 3309 B sig, 1952 B public key (modelled assumption) | 32 + 1568 B client, 32 + 1568 B server | Yes (model) |
| `aegis-pq-only-768` | none | ML-KEM-768, 1184 B encapsulation key, 1088 B ciphertext | ML-DSA-65, 3309 B sig, 1952 B public key (modelled assumption) | 1184 B client, 1088 B server | Yes (model) |
| `aegis-legacy-rsa` | legacy RSA-style exchange (weak; exists for downgrade demos) | none | legacy (weak) | not modelled in detail; deliberately the weak floor case | No |

Reading the table honestly: a hybrid handshake moves roughly an order of
magnitude more key-establishment bytes than the classical baseline before
signatures are counted, and a post-quantum signature is roughly fifty times
the modelled Ed25519 signature size. Those ratios — not any absolute
security claim — are what the benchmark reports.

## 8. Honest limits

- No real cryptography: no key exchange, no AEAD, no signatures are computed.
- No authentication story: identities, certificates, and trust anchors are
  out of scope, so "the server" is whoever answers.
- No formal analysis, no side-channel resistance, no constant-time anything.
- Modelled costs are accounting inputs, not latency measurements; real
  latency depends on implementation, hardware, and network.
- The HNDL model assumes its conclusion's inputs; it compares suites, it
  does not predict quantum timelines.
- Interop is modelled as a policy flag, not tested against any real stack.

See `THREAT_MODEL.md` for what this does not defend against and
`WHY_NOT_YET.md` for why real migration is slower than this sketch.
