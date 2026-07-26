# Dynamic Fire Evacuation Router — Software Simulation & MicroPython Prototype

A fully self-contained simulation of a decentralized fire-evacuation mesh
network: multi-sensor fusion, dynamic exponential-weight pathfinding,
simulated mesh comms with packet loss/corruption, and a live "Fire
Commander" dashboard that doubles as the judge injection tool.

The core pathfinding, node, and networking logic is written using **strict MicroPython-compatible constructs**, allowing the exact core modules to run unmodified on physical ESP32 microcontrollers.

## Run it

```bash
pip install -r requirements.txt
python3 server.py
```

Open **http://localhost:5050**. The floor plan renders live and updates
every 300ms. Click any non-exit room to select it, then use the buttons on
the right to inject **Slow Smolder** or **Flashover**, or **Clear Zone**.
Corridors animate green → amber → pulsing red and "chase" toward the
nearest safe exit as hazard state changes.

For scripted/automated test runs (what a judge might use to test a fixed
scenario without clicking):

```bash
python3 inject_cli.py N12 flashover
python3 inject_cli.py --scenario-file demo_scenario.json
```

## Two-Layer Architecture

```
 ┌─────────────────────────────────────────────────────────────┐
 │               MicroPython MCU Core Layer                    │
 │               (node_mcu.py, router.py, mesh_net.py, hal.py) │
 ├─────────────┐   broadcasts sensor vector    ┌─────────────┤
 │  Node N01   │ ─────────────────────────────▶│  Node N02   │   (x12 nodes,
 │ (room MCU)  │◀───────────────────────────── │ (room MCU)  │    4x3 grid,
 └─────────────┘       ESPNowStub / MeshNet    └─────────────┘    2 exits)
        │               (5% drop, 3% corrupt)          │
        ▼                                              ▼
 ┌─────────────────────────────────────────────────────────────┐
 │  Router.recompute() — multi-source Dijkstra from every exit │
 │  cost = base_dist * exp(K_T·ΔT_norm + K_S·smoke_norm)       │
 │         * (1 + K_O · occupancy) * (1e6 if flame)            │
 └─────────────────────────────────────────────────────────────┘
        │
        ▼
 ┌─────────────────────────────────────────────────────────────┐
 │          CPython Dashboard Host (server.py)                 │
 │  = Fire Commander Laptop Web Host (Flask + Live SVG)        │
 └─────────────────────────────────────────────────────────────┘
```

### Sensor fusion formula

```
cost(u,v) = base_dist * exp(K_T * norm_temp + K_S * norm_smoke) * (1.0 + K_O * occupancy) * flame_penalty
norm_temp  = max(0, temp - 22°C) / 25
norm_smoke = smoke_ppm / 400
occupancy_penalty = 1.0 + 0.15 * (occupancy_a + occupancy_b)
flame_penalty = 1,000,000 if either endpoint reports flame, else 1
```

### MicroPython & ESP32 Hardware Compatibility

The core domain modules are engineered to run under **MicroPython v1.19+** on ESP32 microcontrollers:

| Core Module | MicroPython / ESP32 Role | CPython Simulation Role |
|---|---|---|
| `hal.py` | Interfaces with physical GPIO/ADC (DHT22, MQ-135, IR flame) | Returns simulated node sensor values |
| `node_mcu.py` | Models room MCU node state without `@dataclass` or CPython types | Manages 12 simulated room nodes |
| `router.py` | Pure MicroPython multi-source Dijkstra pathfinder (`float('inf')`) | Recomputes routing graph every 300ms |
| `mesh_net.py` | Wraps ESP-NOW radio send/receive callbacks (`espnow.ESPNow()`) | Simulates packet loss (5%) & corruption (3%) |
| `scenario.py` | Standard function fire timeline generator | Drives test hazard injections |
| `server.py` | Not deployed on MCU (runs on laptop/Pi) | Serves web visualizer & judge controls |

## Mapping to evaluation criteria

| Criterion | Where it's demonstrated |
|---|---|
| Algorithm Responsiveness & Sensor Fusion (30%) | `router.py: edge_cost()`, `Router.recompute()`; live `recompute_ms` readout on dashboard, typically <1ms, well under the 300ms bar |
| Simulation Quality & Demonstration (20%) | `scenario.py` (slow-smolder vs flashover timelines), `inject_cli.py` scripted runs, click-to-inject dashboard |
| Visual Interface & Usability Clarity (15%) | Live SVG floor plan, green/amber/pulsing-red corridor states, animated "chasing" dash toward nearest exit, FALLBACK badges |
| Multi-Node Communication Logic (10%) | `mesh_net.py` broadcast model with realistic loss/corruption |
| Fail-Safe Operation (10%) | Stale-data fallback flagging, corrupted-payload rejection, both visible live in the event log |
| Solution Pitch & Presentation (15%) | See `presentation.pptx` and `engineering_report.pdf` |

