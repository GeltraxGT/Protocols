"""GF(2^8) arithmetic for Prism Protocol.

RESEARCH TOY -- do not use in production.

Field defined by the irreducible polynomial 0x11b
(x^8 + x^4 + x^3 + x + 1, the AES polynomial).  Multiplication and
division use log/exp tables built with generator 3, which is a
primitive element of this field, so the tables cover all 255
non-zero elements exactly once.
"""

_POLY = 0x11B
_GENERATOR = 3


def _build_tables():
    exp = [0] * 512  # doubled so log sums need no mod on the hot path
    log = [0] * 256
    x = 1
    for i in range(255):
        exp[i] = x
        log[x] = i
        # Multiply by the generator (3 = x + 1) in the field.
        x ^= (x << 1)
        if x & 0x100:
            x ^= _POLY
    for i in range(255, 512):
        exp[i] = exp[i - 255]
    return exp, log


_EXP, _LOG = _build_tables()


def _check(value, name):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int in 0..255, got {value!r}")
    if not 0 <= value <= 255:
        raise ValueError(f"{name} must be in 0..255, got {value}")
    return value


def gf_mul(a, b):
    """Multiply two GF(256) elements."""
    _check(a, "a")
    _check(b, "b")
    if a == 0 or b == 0:
        return 0
    return _EXP[_LOG[a] + _LOG[b]]


def gf_div(a, b):
    """Divide GF(256) element ``a`` by ``b``; ``b`` must be non-zero."""
    _check(a, "a")
    _check(b, "b")
    if b == 0:
        raise ZeroDivisionError("gf_div by zero")
    if a == 0:
        return 0
    return _EXP[(_LOG[a] - _LOG[b]) % 255]


def gf_pow(a, p):
    """Raise GF(256) element ``a`` to non-negative integer power ``p``.

    ``gf_pow(0, 0)`` is 1 by convention (empty product), matching
    Python's ``0 ** 0``.
    """
    _check(a, "a")
    if isinstance(p, bool) or not isinstance(p, int) or p < 0:
        raise ValueError(f"exponent must be a non-negative int, got {p!r}")
    if p == 0:
        return 1
    if a == 0:
        return 0
    return _EXP[(_LOG[a] * p) % 255]
