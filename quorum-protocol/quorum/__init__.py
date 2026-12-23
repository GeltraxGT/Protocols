"""Quorum Protocol core: Shamir sharing, approval workflow, simulation.

RESEARCH TOY -- do not use in production.  Threshold communication
simulation: no real threshold signatures, no real key material, no
security claim.  See CONTRACT.md and each submodule's docstring.
"""

from .shamir import PRIME, combine, reconstruct, split
from .sim import POLICIES, SCENARIOS, run_benchmark, run_simulation
from .workflow import Proposal, QuorumGroup

__all__ = [
    "PRIME",
    "split",
    "combine",
    "reconstruct",
    "Proposal",
    "QuorumGroup",
    "POLICIES",
    "SCENARIOS",
    "run_simulation",
    "run_benchmark",
]
