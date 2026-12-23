"""Toy two-volume container layering for the Mirage Protocol simulation.

RESEARCH TOY -- NOT CRYPTOGRAPHY, NOT A SECURITY PRODUCT.

This module exists only so the simulation (and the demo) can show the
*shape* of a deniable container: one fixed-size blob holding a "real"
slot and a "decoy" slot, each XORed with a key-derived byte stream.
It provides no confidentiality, no integrity, and no deniability:

* XOR with a key-derived stream and no authentication is malleable;
  flipping a ciphertext bit flips the corresponding plaintext bit.
* There is no key stretching, no salt discipline worth the name, and
  nothing stops offline guessing of either key.
* The fixed slot size leaks an upper bound on both messages, and the
  mere presence of a two-slot container is itself a signal.
* A wrong key is detected only because the embedded length prefix
  usually becomes implausible -- that is an accident of the format,
  not an authentication check, and it must not be relied on.

Do not use this to protect anything.  It is a labelled prop for
studying why plausible-deniability schemes struggle in practice
(metadata, behaviour, believability decay), per CONTRACT.md.
"""

from __future__ import annotations

import hashlib
import struct

__all__ = [
    "MAGIC",
    "SLOT_BLOCK",
    "toy_seal",
    "toy_open",
    "container_size",
    "plain_size",
]

MAGIC = b"MIRAGE-TOY-v1\x00\x00\x00"  # 16 bytes, deliberately obvious
SLOT_BLOCK = 256  # slot sizes are rounded up to this many bytes
_HEADER = struct.Struct(">16sI")  # magic, slot_size
_LEN = struct.Struct(">I")  # plaintext length prefix inside each slot


def _stream(key: bytes, nonce: bytes, length: int) -> bytes:
    """Key-derived byte stream (SHAKE-256).  Toy only -- see module doc."""
    if not key:
        raise ValueError("key must be non-empty")
    return hashlib.shake_256(key + b"|" + nonce).digest(length)


def _xor(data: bytes, stream: bytes) -> bytes:
    return bytes(a ^ b for a, b in zip(data, stream))


def _slot_size(real: bytes, decoy: bytes) -> int:
    need = max(len(real), len(decoy)) + _LEN.size
    return max(SLOT_BLOCK, -(-need // SLOT_BLOCK) * SLOT_BLOCK)


def plain_size(message: bytes) -> int:
    """Bytes a plain (single-volume) encoding of ``message`` would take."""
    return _LEN.size + len(message)


def container_size(real: bytes, decoy: bytes) -> int:
    """Bytes the toy two-slot container for these messages would take."""
    return _HEADER.size + 2 * _slot_size(real, decoy)


def _seal_slot(message: bytes, key: bytes, nonce: bytes, slot_size: int) -> bytes:
    body = _LEN.pack(len(message)) + message
    body = body + b"\x00" * (slot_size - len(body))
    return _xor(body, _stream(key, nonce, slot_size))


def toy_seal(real: bytes, decoy: bytes, real_key: bytes, decoy_key: bytes,
             nonce: bytes = b"toy-nonce") -> bytes:
    """Seal ``real`` and ``decoy`` into one fixed-size toy container.

    Both slots are the same size, so the blob does not reveal which
    message is longer -- but it does reveal that a two-slot container
    exists and an upper bound on both lengths.  NOT cryptography.
    """
    if not isinstance(real, (bytes, bytearray)):
        raise TypeError("real must be bytes")
    if not isinstance(decoy, (bytes, bytearray)):
        raise TypeError("decoy must be bytes")
    if real_key == decoy_key:
        raise ValueError("real_key and decoy_key must differ")
    slot = _slot_size(bytes(real), bytes(decoy))
    return (
        _HEADER.pack(MAGIC, slot)
        + _seal_slot(bytes(real), real_key, nonce + b"|real", slot)
        + _seal_slot(bytes(decoy), decoy_key, nonce + b"|decoy", slot)
    )


def toy_open(blob: bytes, key: bytes, slot: str = "real",
             nonce: bytes = b"toy-nonce") -> bytes:
    """Open one slot (``"real"`` or ``"decoy"``) of a toy container.

    There is no authentication: a wrong key yields garbage, and the
    ``ValueError`` below fires only when that garbage length prefix is
    implausible.  That is a formatting accident, not a security check.
    """
    if slot not in ("real", "decoy"):
        raise ValueError("slot must be 'real' or 'decoy'")
    if len(blob) < _HEADER.size:
        raise ValueError("blob too short to be a toy container")
    magic, slot_size = _HEADER.unpack(blob[:_HEADER.size])
    if magic != MAGIC:
        raise ValueError("not a Mirage toy container (bad magic)")
    if len(blob) != _HEADER.size + 2 * slot_size:
        raise ValueError("toy container has inconsistent length")
    start = _HEADER.size + (0 if slot == "real" else slot_size)
    cipher = blob[start:start + slot_size]
    body = _xor(cipher, _stream(key, nonce + b"|" + slot.encode(), slot_size))
    (length,) = _LEN.unpack(body[:_LEN.size])
    if length > slot_size - _LEN.size:
        raise ValueError(
            "implausible length prefix (wrong key or corrupted toy blob; "
            "this format has no authentication)"
        )
    return body[_LEN.size:_LEN.size + length]
