"""Abacus Protocol: bead arithmetic as visible state (research toy)."""

from .core import Abacus, Rod
from .sim import POLICIES, SCENARIOS, run_benchmark, simulate

__all__ = [
    "Abacus",
    "Rod",
    "POLICIES",
    "SCENARIOS",
    "run_benchmark",
    "simulate",
]
