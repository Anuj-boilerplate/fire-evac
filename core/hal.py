"""
hal.py
------
Hardware Abstraction Layer for ESP32 MicroPython deployment & CPython digital twin simulation.
"""

class SensorHAL:
    """Drop-in hardware interface. Swap this single class for real ESP32 I/O."""

    def read_temperature(self, node):
        return node.temp_c

    def read_smoke_ppm(self, node):
        return node.smoke_ppm

    def read_flame(self, node):
        return node.flame

    def set_led_direction(self, node, next_hop_id, hazard_level):
        pass
