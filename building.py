"""
building.py — Forwarder module for backward compatibility.
Delegates to core package.
"""
from core import Node, Building, Router, edge_cost, AMBIENT_C, TEMP_SCALE, SMOKE_SCALE, STALE_AFTER_SEC, K_T, K_S, K_O, FLAME_PENALTY

__all__ = [
    "Node", "Building", "Router", "edge_cost",
    "AMBIENT_C", "TEMP_SCALE", "SMOKE_SCALE", "STALE_AFTER_SEC",
    "K_T", "K_S", "K_O", "FLAME_PENALTY"
]
