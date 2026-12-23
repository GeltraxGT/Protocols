"""Mirage Protocol -- RESEARCH TOY, NOT A SECURITY PRODUCT.

A simulation of decoy / plausible-deniability communication and why
deniability largely fails in practice (believability decay, forensic
detection, metadata leak, maintenance burden).  Nothing here protects
anyone.  See CONTRACT.md.
"""

from .container import container_size, plain_size, toy_open, toy_seal
from .core import POLICIES, SCENARIOS, run_simulation, run_trace

__all__ = [
    "POLICIES",
    "SCENARIOS",
    "run_simulation",
    "run_trace",
    "toy_seal",
    "toy_open",
    "container_size",
    "plain_size",
]
