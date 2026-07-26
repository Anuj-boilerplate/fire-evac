"""
node.py
-------
Node domain model for room MCU locations.
MicroPython-compatible construct without dataclass dependencies.
"""
import time
from core.hal import SensorHAL

AMBIENT_C = 22.0
TEMP_SCALE = 25.0
SMOKE_SCALE = 400.0
STALE_AFTER_SEC = 4.0

hal = SensorHAL()


class Node:
    """Represents a physical room/corridor junction MCU node."""

    def __init__(self, nid, x, y, is_exit=False):
        self.id = str(nid)
        self.x = int(x)
        self.y = int(y)
        self.is_exit = bool(is_exit)
        self.temp_c = AMBIENT_C
        self.smoke_ppm = 0.0
        self.flame = False
        self.occupancy = 0
        self.last_update = time.time()
        self.stale = False
        self.scenario = "clear"
        self.scenario_tick = 0

    def update_hardware_sensors(self):
        """Poll physical hardware sensors via HAL."""
        self.temp_c = hal.read_temperature(self)
        self.smoke_ppm = hal.read_smoke_ppm(self)
        self.flame = hal.read_flame(self)

    def hazard_score(self):
        """0..1+ composite hazard score used for color / visual state."""
        t = max(0.0, self.temp_c - AMBIENT_C) / TEMP_SCALE
        s = self.smoke_ppm / SMOKE_SCALE
        base = min(1.0, (t + s) / 4.0)
        return 1.0 if self.flame else base

    def to_dict(self):
        return {
            "id": self.id,
            "x": self.x,
            "y": self.y,
            "is_exit": self.is_exit,
            "temp_c": round(self.temp_c, 1),
            "smoke_ppm": round(self.smoke_ppm, 1),
            "flame": self.flame,
            "occupancy": self.occupancy,
            "hazard": round(self.hazard_score(), 3),
            "stale": self.stale,
            "scenario": self.scenario,
        }
