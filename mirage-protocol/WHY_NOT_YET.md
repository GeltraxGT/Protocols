# Mirage Protocol — Why Not Yet

> ## ⚠ RESEARCH TOY — NOT A SECURITY PRODUCT
>
> **Nothing here protects anyone, and nothing here is ready to.** This
> document lists why plausible-deniability communication is not a solved,
> shippable feature — and why this repository is a simulation of that
> unsolvedness rather than a product. No instructions to evade law; where
> disclosure is legally required, deniability is not a loophole, it is a
> liability. Get legal advice for real situations.

Short version: deniable encryption has been a research topic for decades,
and the cryptography is the *easy* part. Everything around it —
usability, believability over time, metadata, law, and social reality —
remains open. A toy that hides those problems behind a good score would
be dishonest, so this project measures them instead.

## 1. Usability: the decoy is a second life to maintain

A decoy volume is not set-and-forget. To stay believable it needs fresh
innocent content, plausible timestamps, and a usage pattern matching the
story it tells — indefinitely, including when the user is tired, rushed,
ill, or frightened. The simulation counts this as `maintenance_cost` and
`usability_cost` because it is real work with real failure modes:

- Upkeep competes with actually using the device; skipped upkeep is
  exactly what makes a decoy stale and detectable.
- The user must remember which volume they are in, which key opens
  which, and never cross-contaminate content between them. One mistake
  can expose the real volume or corrupt the decoy's story permanently.
- Recovery is a trap: backups, sync, and device replacement must
  reproduce the decoy's history faithfully, or the restored decoy
  contradicts its own past.
- The people most tempted by deniability are often those under the most
  stress — the worst conditions for flawless, indefinite performance.

No interface design has solved "maintain a convincing fake life forever,
without errors, for free." Until one does, usability alone is a blocker.

## 2. Believability decay

Believability is perishable. A decoy created today is plausible today;
months later (`long_term` scenario) its content, timestamps, and
patterns must still match a life that has moved on. Decay is driven by
staleness, thinness, and behavioural mismatch, and it is asymmetric: the
user must be consistent every day, an analyst needs one inconsistency
once. Research on deniable storage and decoy systems keeps rediscovering
that *lived-in depth* — the incidental artefacts real use leaves across
a whole device — is far harder to fabricate than a folder of innocent
files. The model decays believability unless upkeep is paid; reality
decays it faster, along dimensions the model does not know about.

## 3. Metadata

Content deniability does not address metadata, and metadata is often the
point. Who communicates with whom, when, how often, and how much is
visible to network observers and providers regardless of what any volume
contains. Cover traffic (`deniable_mirage`) blurs some of this at steep
overhead cost, but endpoints remain, total volume remains, the mirage
client's own fingerprint remains, and peers' devices and backups hold
their own records. Closing the metadata gap is a separate, also-unsolved
research programme (mix networks, private retrieval, and their own
usability costs); bolting a decoy onto a metadata-rich system protects
the diary's pages while leaving its cover, address, and delivery route
in plain sight.

## 4. Legal and social limits

Even a technically perfect decoy runs into non-technical walls:

- **Compelled disclosure.** Many jurisdictions can order keys/passwords
  disclosed or penalise refusal; presenting a decoy where full
  disclosure is required can itself be an offence. Deniability does not
  repeal a court order.
- **Search powers and context.** Borders, workplaces, schools, and
  custodial settings have their own rules; possession of deniability
  tooling can attract suspicion or adverse inference rather than deflect
  it.
- **Social reality.** A decoy is a maintained deception. Discovery — or
  mere suspicion — can escalate a confrontation, endanger the user, and
  destroy trust with family, colleagues, and officials. Software cannot
  model, let alone mitigate, a suspicious human with power.
- **Ethics of shipping.** Releasing a half-working deniability tool
  invites reliance it cannot support. The gap between "benchmark score"
  and "safe" is where people get hurt; this project refuses to blur it.

## 5. Years of research still needed

Honestly scoped, a responsible deniability system would need, at minimum:

1. Cryptographic constructions with peer-reviewed deniability proofs
   under realistic adversary models — including offline forensic access,
   not just a single live presentation.
2. Forensic-consistency research: decoys that survive whole-device
   analysis, backups, sync, and app-ecosystem artefacts.
3. Longitudinal usability studies: can ordinary people maintain decoys
   for months without fatal slips, and at what cost to their lives?
4. Metadata protection that composes with deniability at tolerable
   overhead, evaluated against real network observation.
5. Legal analysis per jurisdiction and clear guidance on where
   deniability is unlawful or counterproductive — before, not after,
   anyone relies on it.
6. Independent security audits, red-team exercises against the decoy
   (not just the crypto), and published failure rates.

That is years of work by specialists, with no guarantee the answer is
ever "yes, ship it." Some of these problems may be fundamental rather
than merely unfinished — believability against a patient human with
metadata and legal power may not have a technical solution at all.

## 6. What this project does instead

Mirage Protocol models the trade-offs, benchmarks deniable policies
against plain end-to-end encryption on identical seeded demand, and
publishes the losses: overhead paid, upkeep demanded, believability
decayed, metadata leaked, detection probability risen. If the numbers
ever look good, the correct reading is "the model is missing something,"
starting with everything in Sections 1–5. That scepticism is the
deliverable.
