# Typewriter Protocol

Mechanical text entry as a protocol: every key swings a typebar to one common
print point — a shared bus. Strike neighbouring bars too fast and they jam.
Ribbon ink depletes and fades, the carriage must be thrown back every line,
capitals cost a shift. Layout decides which letters sit next to each other
in the basket, so layout decides which digraphs are dangerous.

**Live demo:** https://geltraxgt.github.io/typewriter-protocol/
**Spec:** [SPEC.md](SPEC.md) · **Contract:** [CONTRACT.md](CONTRACT.md)

![Demo](docs/screenshots/demo.png)
![Typebars, carriage, ribbon](docs/screenshots/typewriter.gif)

> **QWERTY history is contested.** The popular story — QWERTY was designed
> to stop typebar jams by separating common letter pairs — is one account
> among several. Telegraph-operator familiarity and Remington
> marketing/standardisation explanations also have documentary support, and
> historians disagree on the weight of each. This repo simulates the
> mechanics the story is about; it does not settle the history, and its
> results are not historical evidence.

## Model

Python stdlib simulation (`typewriter/`), deterministic, identical seeded
text/interval/jam-roll trace across layouts — layouts differ only in typebar
slot distance. Jam probability rises as the inter-key interval shrinks below
a typebar-return threshold for adjacent slots; a jam costs unjam+retype time
(characters are not lost). Ribbon: two tracks, ink depletes per strike,
print fades below a threshold, auto-reversal, replacement when both tracks
run low. Carriage return every 72 chars, shift cost per capital. All
constants are invented and disclosed in the core docstring and SPEC.

Layouts: `qwerty`, `dvorak`, `colemak`, `alphabetical`.
Scenarios: `slow` (25 wpm), `office` (45), `fast` (80), `burst`,
`long_document` (12k chars), `worn_ribbon`.

## Benchmark (real run, `bench/results.json`, 4 layouts × 6 scenarios × 3 seeds)

Jams per 1,000 chars / effective wpm (means):

| scenario | qwerty | dvorak | colemak | alphabetical |
|---|---|---|---|---|
| slow (25) | 0.00 / 24.0 | 0.00 / 24.0 | 0.00 / 24.0 | 0.17 / 24.0 |
| office (45) | 7.00 / 39.3 | 6.22 / 39.6 | 7.00 / 39.3 | **4.11 / 40.4** |
| fast (80) | 16.44 / 55.6 | 22.77 / 51.4 | 23.66 / 50.8 | **15.44 / 56.3** |
| burst | 16.88 / 42.2 | 20.32 / 40.8 | 22.54 / 40.0 | **16.77 / 42.2** |
| long_document | 7.64 / 42.1 | 9.94 / 41.2 | 10.14 / 41.1 | **7.22 / 42.3** |
| worn_ribbon | 4.55 / 38.3 | 6.22 / 37.7 | 5.66 / 37.9 | **4.33 / 38.4** |

## Honest reading

- **Alphabetical wins almost everywhere in this model** — the anti-jam and
  ergonomic stories both lose to ABC order under slot adjacency. That says
  more about the model than about history: adjacency here is row-major layout
  position, and Dvorak/Colemak cluster common letters in neighbouring
  home-row slots (adjacent-digraph rate 0.29–0.36 vs QWERTY 0.21–0.24), so
  the very clustering that helps fingers hurts typebars. Real baskets were
  not obliged to mirror key rows exactly, and no real machine was measured.
- **Slow typing never jams** (except a trace alphabetical jam): below the
  return threshold speed, layout is irrelevant to jams. The whole problem
  only exists because people got fast.
- **Effective speed is capped by mechanics, not fingers:** 80 nominal wpm
  becomes ~51–56 effective once unjams, carriage returns and shifts are
  paid. Burst typing jams like fast typing despite a lower mean speed —
  jams live in the bursts.
- **Ribbon is a slow tax:** worn ribbon fades 1,612 of 3,000 chars and forces
  a mid-document replacement; long document fades 2,277 chars with 5
  reversals and 1 replacement. Faded counts are layout-independent (same
  trace) — ink does not care about your layout.
- QWERTY beats Dvorak/Colemak on jams here but loses to alphabetical, so
  even inside the model the popular story is at best half-supported.

## Run it

```sh
./bin/typewriter demo
./bin/typewriter sim --policy qwerty --scenario fast --seed 42
./bin/typewriter bench          # writes bench/results.json
python3 -m unittest discover -s tests
```

Exit codes: 0 ok, 2 usage / core absent (bench refuses rather than
fabricates), 1 failure.

## Honest limits

Simulation only: invented jam curve, costs, ink rates and text corpus
(Zipf-weighted common words); slot adjacency is a modelling choice, not a
measured basket; no finger travel, learning, error rates, or real
typewriters measured — so this says nothing about which layout a human
should type on. Demo mirrors the model qualitatively (42-char lines, jammed
character not printed) and is labelled illustrative; benchmark numbers come
from the Python core. Future work: basket-order permutations independent of
key rows, digraph-corpus sensitivity, second implementation against SPEC.

MIT. Crazy slate 10.
