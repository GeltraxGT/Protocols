"""Core simulation for the Typewriter Protocol.

Mechanical text entry modelled as a protocol: typebars swing to a common
print point, fast strikes of neighbouring typebars can jam, ribbon ink
depletes and fades, carriage returns and shift keys cost time, and the
keyboard layout determines which letter pairs sit in neighbouring typebar
slots.

Honest-model notes (assumptions, not historical claims)
-------------------------------------------------------
* **Adjacency = layout slot distance.** Each layout's rows are concatenated
  in row-major order and every key (including punctuation keys, which occupy
  real typebar slots) is assigned a slot index. Two letters are "adjacent"
  when their slot indices differ by 1; distance 2 and 3 carry smaller jam
  weights. This is a deliberate simplification: a real typebar basket's
  physical order need not match the keyboard's row-major order, and row
  boundaries (e.g. QWERTY ``p`` next to ``a``) count as basket neighbours
  by construction. The simulation therefore tests the *slot-adjacency
  story* of layout design, not real machines.
* **Identical seeded trace across layouts.** The text, the per-character
  inter-key intervals, and the per-character random rolls are generated
  from the seed alone (plus scenario length/speed), never from the layout.
  Only the slot distance of each digraph changes between layouts, so any
  difference in jams is attributable to layout alone. A real typist would
  also slow down for awkward digraphs and layouts differ in finger travel;
  neither effect is modelled.
* **Jam probability** rises as the inter-key interval shrinks below a
  typebar-return threshold, scaled by slot adjacency. A jammed strike does
  not print; the operator unjams (fixed cost) and retypes the character,
  so ``chars_completed == chars_attempted`` and jams show up as lost time.
* **Ribbon** has two ink tracks. The active track depletes per strike;
  every ``RIBBON_TRAVEL_STRIKES`` strikes the ribbon auto-reverses onto the
  other track. A character prints faded when the active track's ink is
  low. When both tracks fall below the replacement threshold the operator
  replaces the ribbon (fixed cost, ink reset to full).
* **Carriage** returns every ``LINE_LENGTH`` characters at a fixed cost;
  **shift** adds a fixed cost per capital letter.
* Whether QWERTY was actually designed to prevent jams is historically
  contested; this module makes no claim about it. It only measures what
  the slot-adjacency model predicts.

Python standard library only; fully deterministic for a given
``(policy, scenario, seed)`` triple.
"""

from __future__ import annotations

import random

__all__ = ["LAYOUTS", "POLICIES", "SCENARIOS", "run_simulation"]

# --------------------------------------------------------------------------
# Layouts: rows of keys, top to bottom. Punctuation keys are included
# because they occupy typebar slots and therefore shift slot indices.
# --------------------------------------------------------------------------

LAYOUTS = {
    "qwerty": ("qwertyuiop", "asdfghjkl;", "zxcvbnm,."),
    # Dvorak: top row starts with quote/comma/period keys.
    "dvorak": ("',.pyfgcrl", "aoeuidhtns", ";qjkxbmwvz"),
    "colemak": ("qwfpgjluy;", "arstdhneio'", "zxcvbkm,."),
    # Plain alphabetical order, ten keys per row; no punctuation row keys.
    "alphabetical": ("abcdefghij", "klmnopqrst", "uvwxyz"),
}

POLICIES = tuple(LAYOUTS)


def _slot_map(layout: str) -> dict:
    """Map each letter to its row-major typebar slot index."""
    slots = {}
    index = 0
    for row in LAYOUTS[layout]:
        for key in row:
            if key.isalpha():
                slots[key] = index
            index += 1
    return slots


_SLOT_MAPS = {name: _slot_map(name) for name in LAYOUTS}

# --------------------------------------------------------------------------
# Scenarios: typing speed, document length, and starting ribbon state.
# ``burst`` keeps the same mean interval as its nominal speed but types in
# fast bursts separated by slow stretches (see ``_interval_multiplier``).
# --------------------------------------------------------------------------

SCENARIOS = {
    "slow": {"wpm": 25, "chars": 2000, "initial_ink": 1.0},
    "office": {"wpm": 45, "chars": 3000, "initial_ink": 1.0},
    "fast": {"wpm": 80, "chars": 3000, "initial_ink": 1.0},
    "burst": {"wpm": 55, "chars": 3000, "initial_ink": 1.0},
    "long_document": {"wpm": 50, "chars": 12000, "initial_ink": 1.0},
    "worn_ribbon": {"wpm": 45, "chars": 3000, "initial_ink": 0.32},
}

# Model constants (documented assumptions, not measured machine data).
LINE_LENGTH = 72               # characters per carriage line
CARRIAGE_RETURN_S = 1.2        # manual return lever + line feed
SHIFT_COST_S = 0.18            # extra time to hold shift for a capital
UNJAM_COST_S = 2.8             # stop, free the typebars, retype
TYPEBAR_RETURN_S = 0.35        # interval below which jams become possible
JAM_MAX_P = 0.65               # jam probability cap for adjacent slots
RIBBON_TRAVEL_STRIKES = 1500   # strikes before auto-reverse to other track
RIBBON_REVERSAL_S = 0.8        # brief pause while the ribbon reverses
INK_PER_STRIKE = 0.00018       # active-track ink depletion per strike
FADED_INK = 0.45               # active ink below this prints faded
REPLACE_INK = 0.30             # replace ribbon when both tracks below this
RIBBON_REPLACEMENT_S = 45.0    # manual ribbon change

# Jam weight by slot distance; distance 0 (same key repeated) is small but
# non-zero because the same typebar must fully return before restriking.
_ADJACENCY_WEIGHT = {0: 0.05, 1: 1.0, 2: 0.45, 3: 0.15}

# Common English words; sampling them produces realistic digraph frequencies
# (th, he, er, an, ...) without embedding a corpus. Frequencies are roughly
# ordered: earlier words are sampled more often via a Zipf-like weight.
_WORDS = (
    "the of and a to in is you that it he was for on are as with his they i "
    "at be this have from or one had by word but not what all were we when "
    "your can said there use an each which she do how their if will up other "
    "about out many then them these so some her would make like him into "
    "time has look two more write go see number no way could people my than "
    "first water been call who oil its now find long down day did get come "
    "made may part over new sound take only little work know place year live "
    "me back give most very after thing our just name good sentence man "
    "think say great where help through much before line right too mean old "
    "any same tell boy follow came want show also around form three small "
    "set put end does another large must big even such because turn here "
    "why ask went men read need land different home us move try kind hand "
    "picture again change off play spell air away animal house point page "
    "letter mother answer found study still learn should world high every "
    "near add food between own below country plant last school father keep "
    "tree never start city earth eye light thought head under story saw "
    "left few while along might close something seem next hard open example "
    "begin life always those both paper together got group often run"
).split()


_WORD_CUM_WEIGHTS = []
_total = 0.0
for _i in range(len(_WORDS)):
    _total += 1.0 / (_i + 1) ** 0.7
    _WORD_CUM_WEIGHTS.append(_total)


def _generate_text(rng: random.Random, target_chars: int) -> str:
    """Seeded pseudo-English text of at least ``target_chars`` characters.

    Depends only on the RNG stream, so every layout sees identical text
    for the same scenario and seed.
    """
    parts = []
    length = 0
    sentence_start = True
    while length < target_chars:
        word = rng.choices(_WORDS, cum_weights=_WORD_CUM_WEIGHTS, k=1)[0]
        if sentence_start:
            word = word.capitalize()
            sentence_start = False
        parts.append(word)
        length += len(word)
        roll = rng.random()
        if roll < 0.07:
            parts.append(".")
            length += 1
            sentence_start = True
        elif roll < 0.12:
            parts.append(",")
            length += 1
        parts.append(" ")
        length += 1
    return "".join(parts).strip()


def _interval_multiplier(scenario: str, position: int, rng: random.Random) -> float:
    """Per-character interval multiplier (identical trace across layouts).

    Gaussian jitter around 1.0 for steady scenarios. ``burst`` alternates
    40 fast characters (0.45x interval) with 20 slow ones (2.1x), which
    keeps the mean multiplier at exactly 1.0 before jitter.
    """
    jitter = min(1.8, max(0.45, rng.gauss(1.0, 0.18)))
    if scenario == "burst":
        phase = position % 60
        base = 0.45 if phase < 40 else 2.1
        return base * jitter
    return jitter


def _jam_probability(slot_distance: int, interval_s: float) -> float:
    """Jam probability for one strike given slot distance and interval."""
    weight = _ADJACENCY_WEIGHT.get(slot_distance, 0.0)
    if weight == 0.0 or interval_s >= TYPEBAR_RETURN_S:
        return 0.0
    speed_factor = ((TYPEBAR_RETURN_S - interval_s) / TYPEBAR_RETURN_S) ** 1.5
    return JAM_MAX_P * weight * speed_factor


def run_simulation(policy: str, scenario: str, seed: int = 42) -> dict:
    """Run one deterministic simulation.

    Args:
        policy: keyboard layout, one of ``POLICIES``.
        scenario: typing scenario, one of ``SCENARIOS``.
        seed: seed for the text/interval/roll trace. The trace depends on
            the scenario and seed only, so all layouts face identical text
            and timing for a given ``(scenario, seed)``.

    Returns:
        JSON-serialisable dict of metrics (see module docstring).

    Raises:
        ValueError: for an unknown policy or scenario.
    """
    if policy not in LAYOUTS:
        raise ValueError(
            f"unknown policy {policy!r}; expected one of {sorted(LAYOUTS)}"
        )
    if scenario not in SCENARIOS:
        raise ValueError(
            f"unknown scenario {scenario!r}; expected one of {sorted(SCENARIOS)}"
        )

    spec = SCENARIOS[scenario]
    slots = _SLOT_MAPS[policy]

    # Trace generation: seeded by scenario+seed only, never by policy.
    rng = random.Random(f"typewriter:{scenario}:{seed}")
    text = _generate_text(rng, spec["chars"])
    nominal_interval = 60.0 / (spec["wpm"] * 5)  # 5 chars per word
    intervals = [
        nominal_interval * _interval_multiplier(scenario, i, rng)
        for i in range(len(text))
    ]
    jam_rolls = [rng.random() for _ in text]

    total_time = 0.0
    jams = 0
    adjacent_digraphs = 0
    letter_digraphs = 0
    carriage_returns = 0
    shifts = 0
    faded_chars = 0
    ribbon_reversals = 0
    ribbon_replacements = 0
    unjam_time = 0.0

    ink = [spec["initial_ink"], spec["initial_ink"]]  # two ribbon tracks
    active_track = 0
    strikes_since_reverse = 0
    column = 0
    previous_letter = None

    for i, char in enumerate(text):
        interval = intervals[i]
        total_time += interval

        if char == " ":
            previous_letter = None
        else:
            # A physical strike: ink depletes, fading is judged on the
            # active track before this strike's depletion.
            if ink[active_track] < FADED_INK:
                faded_chars += 1
            ink[active_track] = max(0.0, ink[active_track] - INK_PER_STRIKE)
            strikes_since_reverse += 1

            if char.isupper():
                shifts += 1
                total_time += SHIFT_COST_S

            letter = char.lower()
            if letter in slots and previous_letter is not None:
                letter_digraphs += 1
                distance = abs(slots[letter] - slots[previous_letter])
                if distance <= 3:
                    adjacent_digraphs += 1
                if jam_rolls[i] < _jam_probability(distance, interval):
                    jams += 1
                    unjam_time += UNJAM_COST_S
                    total_time += UNJAM_COST_S
            previous_letter = letter if letter in slots else None

            # Ribbon maintenance between strikes.
            if ink[0] < REPLACE_INK and ink[1] < REPLACE_INK:
                ribbon_replacements += 1
                total_time += RIBBON_REPLACEMENT_S
                ink = [1.0, 1.0]
                active_track = 0
                strikes_since_reverse = 0
            elif strikes_since_reverse >= RIBBON_TRAVEL_STRIKES:
                ribbon_reversals += 1
                total_time += RIBBON_REVERSAL_S
                active_track = 1 - active_track
                strikes_since_reverse = 0

        column += 1
        if column >= LINE_LENGTH:
            carriage_returns += 1
            total_time += CARRIAGE_RETURN_S
            column = 0

    chars_attempted = len(text)
    # Jammed strikes are retyped after unjamming, so every character is
    # eventually completed; jams cost time, not characters.
    chars_completed = chars_attempted
    effective_wpm = (chars_completed / 5) / (total_time / 60) if total_time else 0.0

    return {
        "policy": policy,
        "scenario": scenario,
        "seed": seed,
        "chars_attempted": chars_attempted,
        "chars_completed": chars_completed,
        "jams": jams,
        "jam_rate_per_1000": round(1000 * jams / chars_attempted, 3),
        "nominal_wpm": spec["wpm"],
        "effective_wpm": round(effective_wpm, 3),
        "total_time_s": round(total_time, 3),
        "carriage_returns": carriage_returns,
        "ribbon_reversals": ribbon_reversals,
        "ribbon_replacements": ribbon_replacements,
        "faded_chars": faded_chars,
        "ink_remaining": round(sum(ink) / 2, 4),
        # Extra diagnostics beyond the contract minimum.
        "letter_digraphs": letter_digraphs,
        "adjacent_digraphs": adjacent_digraphs,
        "adjacent_digraph_rate": round(
            adjacent_digraphs / letter_digraphs, 4
        ) if letter_digraphs else 0.0,
        "shifts": shifts,
        "unjam_time_s": round(unjam_time, 3),
        "initial_ink": spec["initial_ink"],
    }
