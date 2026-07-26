"""
scenario.py
-----------
Fire timeline generator. MicroPython-compatible scenario driver for test injections.
Drives node sensor values along realistic NIST-inspired fire growth timelines.
"""


def _smolder_temp(t):
    return 22.0 + 0.9 * t


def _smolder_smoke(t):
    val = 25.0 * t
    return 900.0 if val > 900.0 else val


def _flashover_temp(t):
    return 22.0 + 40.0 * t


def _flashover_smoke(t):
    val = 300.0 * t
    return 2500.0 if val > 2500.0 else val


PROFILES = {
    "slow_smolder": {
        "duration_ticks": 40,
        "temp_curve": _smolder_temp,
        "smoke_curve": _smolder_smoke,
        "flame_at": 999,
    },
    "flashover": {
        "duration_ticks": 15,
        "temp_curve": _flashover_temp,
        "smoke_curve": _flashover_smoke,
        "flame_at": 2,
    },
}


def step_scenario(node):
    if node.scenario not in PROFILES:
        return
    profile = PROFILES[node.scenario]
    node.scenario_tick += 1
    t = min(node.scenario_tick, profile["duration_ticks"])
    node.temp_c = profile["temp_curve"](t)
    node.smoke_ppm = profile["smoke_curve"](t)
    if t >= profile["flame_at"]:
        node.flame = True
