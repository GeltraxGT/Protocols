"""Typewriter Protocol: mechanical text entry as a simulated protocol.

Public API: ``run_simulation(policy, scenario, seed=42) -> dict``.
See :mod:`typewriter.core` for the model and its documented assumptions.
"""

from .core import LAYOUTS, POLICIES, SCENARIOS, run_simulation

__all__ = ["LAYOUTS", "POLICIES", "SCENARIOS", "run_simulation"]
