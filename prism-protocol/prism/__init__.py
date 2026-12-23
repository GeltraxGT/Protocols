"""Prism Protocol -- split-spectrum communication.

RESEARCH TOY -- do not use in production.

A message is secret-shared (Shamir over GF(256)) across N channels;
any k shares reconstruct it and fewer than k reveal nothing.  No
single channel or provider sees the whole message or complete
metadata.  See CONTRACT.md for the binding API and the threat model
for what this does *not* protect against.
"""

from .shamir import Share, combine, combine_message, split, split_message
from .sim import POLICIES, SCENARIOS, run_simulation

__all__ = [
    "Share",
    "split",
    "combine",
    "split_message",
    "combine_message",
    "run_simulation",
    "POLICIES",
    "SCENARIOS",
]
