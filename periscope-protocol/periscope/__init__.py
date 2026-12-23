"""Periscope Protocol core simulation (research toy, simulation only).

Indirect observation: a hidden observer raises a periscope whose mirrors
relay a narrow field of view around/over an obstacle.  Raising it buys
coverage and costs exposure -- while up, watchers may spot the mast/glint.

Public API:
    run_simulation(policy, scenario, seed=0, ticks=1200) -> dict
    POLICIES, SCENARIOS
"""

from .simulation import POLICIES, SCENARIOS, generate_world, run_simulation

__all__ = ["POLICIES", "SCENARIOS", "generate_world", "run_simulation"]
