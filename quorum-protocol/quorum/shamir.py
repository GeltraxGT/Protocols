"""Shamir secret sharing over a prime field.

RESEARCH TOY -- do not use in production.  This is an educational
implementation of the mathematics only: no real key material, no
authenticated shares, no side-channel resistance, and no security claim.
A real system needs a vetted threshold-cryptography library, authenticated
share transport, and (ideally) distributed key generation so that no dealer
ever holds the whole secret -- here a dealer plainly does.

The secret is the constant term of a random polynomial of degree ``k - 1``
over GF(PRIME).  Share ``i`` is the point ``(i, p(i))`` for ``i = 1..n``.
Any ``k`` distinct shares interpolate the polynomial and recover ``p(0)``;
``k - 1`` shares are consistent with every possible secret, so
reconstruction from too few shares yields an unrelated field element
rather than an error (``combine`` cannot know what ``k`` was).
"""

from __future__ import annotations

import random
import secrets
from typing import Iterable, List, Optional, Tuple, Union

__all__ = ["PRIME", "FIELD_PRIME", "split", "combine", "reconstruct"]

# 2**127 - 1, a Mersenne prime.  Large enough that guessing / accidental
# collisions in tests are negligible, small enough to stay readable.
PRIME = 2**127 - 1
FIELD_PRIME = PRIME

Share = Tuple[int, int]


def _check_int(name: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int, got {type(value).__name__}")
    return value


def _coefficient(rng, *, nonzero: bool = False) -> int:
    """Draw one polynomial coefficient from ``rng``.

    ``rng`` may be a ``random.Random``-like object (anything with
    ``randrange``), an int seed, or ``None`` for system randomness.
    """
    if rng is None:
        draw = secrets.randbelow
    elif isinstance(rng, int) and not isinstance(rng, bool):
        draw = random.Random(rng).randrange
    elif hasattr(rng, "randrange"):
        draw = rng.randrange
    else:
        raise ValueError("rng must be None, an int seed, or have randrange()")
    while True:
        value = draw(PRIME)
        if value or not nonzero:
            return value


def split(
    secret: int,
    k: int,
    n: int,
    rng: Optional[Union[random.Random, int]] = None,
) -> List[Share]:
    """Split ``secret`` into ``n`` shares, any ``k`` of which reconstruct it.

    RESEARCH TOY -- see module docstring.  ``secret`` must lie in the field
    (``0 <= secret < PRIME``) and ``1 <= k <= n < PRIME``.  Pass a seeded
    ``random.Random`` for reproducible shares in tests/simulation; with no
    ``rng`` coefficients come from :mod:`secrets`.  The leading coefficient
    is forced non-zero so the polynomial really has degree ``k - 1`` (for
    ``k > 1``); otherwise ``k - 1`` shares could accidentally suffice.
    """
    _check_int("secret", secret)
    _check_int("k", k)
    _check_int("n", n)
    if not 0 <= secret < PRIME:
        raise ValueError("secret must satisfy 0 <= secret < PRIME")
    if k < 1:
        raise ValueError("k must be at least 1")
    if n < k:
        raise ValueError("n must be at least k")
    if n >= PRIME:
        raise ValueError("n must be smaller than PRIME")

    # If rng is an int seed, expand it once so successive coefficients are
    # not all drawn from a freshly seeded generator.
    if isinstance(rng, int) and not isinstance(rng, bool):
        rng = random.Random(rng)

    coefficients = [secret]
    for degree in range(1, k):
        coefficients.append(_coefficient(rng, nonzero=(degree == k - 1)))

    shares: List[Share] = []
    for x in range(1, n + 1):
        # Horner evaluation of p(x) mod PRIME.
        y = 0
        for coeff in reversed(coefficients):
            y = (y * x + coeff) % PRIME
        shares.append((x, y))
    return shares


def combine(shares: Iterable[Share]) -> int:
    """Reconstruct the secret from ``shares`` by interpolation at ``x = 0``.

    RESEARCH TOY -- see module docstring.  This is the clearly labelled toy
    reconstruction path: the secret *is* assembled here.  At least one share
    is required, ``x`` coordinates must be distinct and non-zero, and both
    coordinates must lie in the field.  Supplying fewer shares than the
    original threshold does not raise; it returns a wrong field element.
    Supplying more than ``k`` consistent shares still returns the secret.
    """
    points = list(shares)
    if not points:
        raise ValueError("at least one share is required")

    seen_x = set()
    cleaned: List[Share] = []
    for share in points:
        try:
            x, y = share
        except (TypeError, ValueError) as exc:
            raise ValueError(f"share must be an (x, y) pair, got {share!r}") from exc
        _check_int("share x", x)
        _check_int("share y", y)
        if x == 0:
            raise ValueError("share x must be non-zero (x=0 is the secret)")
        if not 0 < x < PRIME:
            raise ValueError("share x must satisfy 0 < x < PRIME")
        if not 0 <= y < PRIME:
            raise ValueError("share y must satisfy 0 <= y < PRIME")
        if x in seen_x:
            raise ValueError(f"duplicate share x coordinate: {x}")
        seen_x.add(x)
        cleaned.append((x, y))

    secret = 0
    for i, (x_i, y_i) in enumerate(cleaned):
        # Lagrange basis polynomial for point i, evaluated at x = 0.
        numerator = 1
        denominator = 1
        for j, (x_j, _y_j) in enumerate(cleaned):
            if i == j:
                continue
            numerator = numerator * (-x_j) % PRIME
            denominator = denominator * (x_i - x_j) % PRIME
        basis = numerator * pow(denominator, -1, PRIME) % PRIME
        secret = (secret + y_i * basis) % PRIME
    return secret


# Descriptive alias; ``combine`` is the contract name.
reconstruct = combine
