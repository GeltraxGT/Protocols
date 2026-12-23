"""Darkroom Protocol.

RESEARCH TOY — simulation only. Not secure messaging. Do not use for real
privacy.

Rendezvous without a directory: rotating dead-drops derived from a shared
secret, postage/rate-cap spam defence, an observer model, and a central
directory baseline, compared on identical seeded demand.
"""

from .core import (
    POLICIES,
    ROTATION_SCHEDULES,
    SCENARIOS,
    DropStore,
    demand_hash,
    derive_drop,
    generate_demand,
    mint_postage,
    run_simulation,
    verify_postage,
)

__all__ = [
    "POLICIES",
    "SCENARIOS",
    "ROTATION_SCHEDULES",
    "DropStore",
    "demand_hash",
    "derive_drop",
    "generate_demand",
    "mint_postage",
    "run_simulation",
    "verify_postage",
]
