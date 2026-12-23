"""Aurora Protocol — storm-aware degraded-mode simulation (research toy)."""
from .core import (METRIC_KEYS, POLICIES, SCENARIOS, Trace, gps_availability_prob,
                   make_trace, radio_success_prob, regime, run_benchmark,
                   simulate)

__all__ = ["METRIC_KEYS", "POLICIES", "SCENARIOS", "Trace",
           "gps_availability_prob", "make_trace", "radio_success_prob",
           "regime", "run_benchmark", "simulate"]
