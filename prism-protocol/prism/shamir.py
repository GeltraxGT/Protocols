"""Shamir secret sharing over GF(256) for Prism Protocol.

RESEARCH TOY -- do not use in production.

Each secret byte is the constant term of an independent random
polynomial of degree k-1 over GF(2^8) (poly 0x11b); share ``i`` is
that polynomial evaluated at x=i for every byte position.  Any k
shares interpolate the constant term back (Lagrange at x=0); fewer
than k shares are consistent with every possible secret byte, so
they reveal nothing information-theoretically -- provided the
coefficients are uniformly random, which is why the default source
is :mod:`secrets`.
"""

import secrets
from dataclasses import dataclass

from .gf256 import gf_div, gf_mul

BUCKETS = (64, 256, 1024, 4096)


@dataclass(frozen=True)
class Share:
    """One Shamir share: evaluation point ``index`` (1..255), the
    reconstruction ``threshold`` k, and the share ``data`` bytes
    (same length as the secret / padded message)."""

    index: int
    threshold: int
    data: bytes


def _as_bytes(value, name):
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value)
    raise ValueError(f"{name} must be bytes-like, got {type(value).__name__}")


def _check_int(value, name):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int, got {value!r}")
    return value


def _random_bytes(count, rng):
    if count == 0:
        return b""
    if rng is None:
        return secrets.token_bytes(count)
    randbytes = getattr(rng, "randbytes", None)
    if callable(randbytes):
        out = randbytes(count)
    elif callable(getattr(rng, "getrandbits", None)):
        out = rng.getrandbits(count * 8).to_bytes(count, "big")
    else:
        raise ValueError("rng must provide randbytes() or getrandbits()")
    out = _as_bytes(out, "rng output")
    if len(out) != count:
        raise ValueError(
            f"rng returned {len(out)} bytes, expected {count}"
        )
    return out


def split(secret, k, n, rng=None):
    """Split ``secret`` into ``n`` shares, any ``k`` of which reconstruct.

    1 <= k <= n <= 255; share indices are 1..n (index 0 is the secret
    itself and is never issued).  Random coefficients come from
    :mod:`secrets` unless ``rng`` (with ``randbytes`` or
    ``getrandbits``, e.g. ``random.Random``) is supplied -- supply a
    seeded rng only for tests/simulation, never for real secrets.
    """
    secret = _as_bytes(secret, "secret")
    _check_int(k, "k")
    _check_int(n, "n")
    if not 1 <= k <= n <= 255:
        raise ValueError(f"need 1 <= k <= n <= 255, got k={k}, n={n}")

    length = len(secret)
    # coefficients[j][i]: coefficient of x^(j+1) for byte position i.
    coeff_blob = _random_bytes((k - 1) * length, rng)
    coefficients = [
        coeff_blob[j * length:(j + 1) * length] for j in range(k - 1)
    ]

    shares = []
    for index in range(1, n + 1):
        data = bytearray(length)
        for i in range(length):
            # Horner evaluation at x=index.
            y = 0
            for j in range(k - 2, -1, -1):
                y = gf_mul(y, index) ^ coefficients[j][i]
            y = gf_mul(y, index) ^ secret[i]
            data[i] = y
        shares.append(Share(index=index, threshold=k, data=bytes(data)))
    return shares


def combine(shares):
    """Reconstruct the secret from at least ``threshold`` shares.

    Raises ValueError on fewer than threshold shares, duplicate
    indices, index 0 (or out of 1..255), and mismatched share
    lengths or thresholds.  Extra shares beyond the threshold are
    accepted and used; they must still be consistent shares.
    """
    shares = list(shares)
    if not shares:
        raise ValueError("no shares supplied")
    for share in shares:
        _check_int(share.index, "share index")
        _check_int(share.threshold, "share threshold")
        _as_bytes(share.data, "share data")
    threshold = shares[0].threshold
    if threshold < 1:
        raise ValueError(f"threshold must be >= 1, got {threshold}")
    if any(s.threshold != threshold for s in shares):
        raise ValueError("mismatched share thresholds")
    if len(shares) < threshold:
        raise ValueError(
            f"need at least {threshold} shares, got {len(shares)}"
        )
    indices = [s.index for s in shares]
    if any(i == 0 for i in indices):
        raise ValueError("share index 0 is invalid (it is the secret)")
    if any(not 1 <= i <= 255 for i in indices):
        raise ValueError("share indices must be in 1..255")
    if len(set(indices)) != len(indices):
        raise ValueError("duplicate share indices")
    length = len(shares[0].data)
    if any(len(s.data) != length for s in shares):
        raise ValueError("mismatched share lengths")

    # Lagrange basis coefficients at x=0:
    #   L_i = prod_{j != i} x_j / (x_i XOR x_j)   (subtraction = XOR)
    basis = []
    for i, share in enumerate(shares):
        num = 1
        den = 1
        for j, other in enumerate(shares):
            if i == j:
                continue
            num = gf_mul(num, other.index)
            den = gf_mul(den, share.index ^ other.index)
        basis.append(gf_div(num, den))

    secret = bytearray(length)
    for pos in range(length):
        acc = 0
        for share, coeff in zip(shares, basis):
            acc ^= gf_mul(share.data[pos], coeff)
        secret[pos] = acc
    return bytes(secret)


def _bucket_size(needed):
    for bucket in BUCKETS:
        if needed <= bucket:
            return bucket
    # Larger payloads: next multiple of 4096.
    return ((needed + 4095) // 4096) * 4096


def pad_to_bucket(data):
    """Prepend a 4-byte big-endian length and zero-pad to a bucket.

    Total length is the smallest of (64, 256, 1024, 4096) that fits
    ``4 + len(data)``, or the next multiple of 4096 beyond that, so
    an observer of the padded length learns only the bucket.
    """
    data = _as_bytes(data, "data")
    needed = 4 + len(data)
    size = _bucket_size(needed)
    return len(data).to_bytes(4, "big") + data + b"\x00" * (size - needed)


def unpad(padded):
    """Inverse of :func:`pad_to_bucket`; validates the length prefix."""
    padded = _as_bytes(padded, "padded")
    if len(padded) < 4:
        raise ValueError("padded data shorter than 4-byte length prefix")
    declared = int.from_bytes(padded[:4], "big")
    if declared > len(padded) - 4:
        raise ValueError(
            f"declared length {declared} exceeds available "
            f"{len(padded) - 4} bytes"
        )
    return padded[4:4 + declared]


def split_message(msg, k, n, rng=None):
    """Pad ``msg`` to a bucket, then split it into ``n`` shares.

    All shares have equal length (the bucket size), so a share's
    length reveals only which bucket the message fell into.
    """
    return split(pad_to_bucket(msg), k, n, rng=rng)


def combine_message(shares):
    """Reconstruct and unpad a message split with :func:`split_message`."""
    return unpad(combine(shares))
