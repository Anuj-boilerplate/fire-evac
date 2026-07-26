"""
meshbus.py — Forwarder module for backward compatibility.
Delegates to core package.
"""
from core import MeshNet as MeshBus, DROP_RATE, CORRUPT_RATE

__all__ = ["MeshBus", "DROP_RATE", "CORRUPT_RATE"]
