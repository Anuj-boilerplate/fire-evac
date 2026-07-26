"""
server.py
---------
CPython Web Server Host ("Fire Commander Laptop").

Architecture:
  1. MicroPython Core Layer (core package: node.py, building.py, router.py, mesh_net.py, scenario.py, hal.py):
     - Uses strictly MicroPython-compatible constructs.
     - Can be flashed and executed directly onto physical ESP32 MCUs.
  2. CPython Host Layer (server.py + templates/index.html + static/):
     - Runs background simulation firmware loop every 300ms.
     - Serves Flask REST API & visualizer dashboard for judges.
"""
import threading
import time
from flask import Flask, jsonify, request, render_template

from core import Building, Router, MeshNet, step_scenario, AMBIENT_C, STALE_AFTER_SEC

app = Flask(__name__)

building = Building()
router = Router(building)
bus = MeshNet()

TICK_SECONDS = 0.3
_lock = threading.Lock()
_last_recompute_ms = 0.0
_running = True


def firmware_loop():
    global _last_recompute_ms
    while _running:
        t_start = time.time()
        with _lock:
            for nid, node in building.nodes.items():
                before = (round(node.temp_c, 1), round(node.smoke_ppm, 1), node.flame)
                if node.scenario != "clear":
                    step_scenario(node)
                building.apply_decay(TICK_SECONDS)

                # Poll hardware/simulated sensors
                node.update_hardware_sensors()

                # Simulate mesh broadcast to neighboring nodes
                neighbor_ids = [v for v, _ in building.neighbors(nid)]
                bus.broadcast(nid, node.to_dict(), neighbor_ids)
                node.last_update = time.time()
                node.stale = False

            # Check stale fail-safe state
            for node in building.nodes.values():
                node.stale = (time.time() - node.last_update) > STALE_AFTER_SEC

            # Recompute evacuation pathfinding graph
            ms = router.recompute()
            _last_recompute_ms = ms

        time.sleep(max(0.0, TICK_SECONDS - (time.time() - t_start)))


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/state")
def api_state():
    with _lock:
        nodes = [n.to_dict() for n in building.nodes.values()]
        edges = []
        for (a, b), base_dist in building.edges.items():
            edge_tuple = (a, b) if a < b else (b, a)
            lit = edge_tuple in router.path_edges
            edges.append({"a": a, "b": b, "base_dist": base_dist, "on_path": lit})
        next_hop = router.next_hop
        dist = {k: (round(v, 1) if v != float("inf") else "BLOCKED") for k, v in router.dist.items()}
        return jsonify({
            "nodes": nodes,
            "edges": edges,
            "next_hop": next_hop,
            "dist": dist,
            "recompute_ms": round(_last_recompute_ms, 2),
            "mesh_stats": bus.stats(),
            "event_log": bus.log[:12],
        })


@app.route("/api/inject", methods=["POST"])
def api_inject():
    data = request.get_json(force=True)
    node_id = data.get("node_id")
    scenario_name = data.get("scenario", "flashover")
    with _lock:
        if node_id not in building.nodes:
            return jsonify({"ok": False, "error": "unknown node"}), 400
        node = building.nodes[node_id]
        if scenario_name == "clear":
            node.scenario = "clear"
            node.scenario_tick = 0
            node.flame = False
            node.temp_c = AMBIENT_C
            node.smoke_ppm = 0.0
        else:
            node.scenario = scenario_name
            node.scenario_tick = 0
        router.recompute()
        bus._record("INJECT " + str(scenario_name) + " at " + str(node_id))
    return jsonify({"ok": True})


@app.route("/api/reset", methods=["POST"])
def api_reset():
    global building, router
    with _lock:
        building = Building()
        router.b = building
        router.recompute()
        bus._record("SYSTEM RESET — all nodes cleared")
    return jsonify({"ok": True})


if __name__ == "__main__":
    t = threading.Thread(target=firmware_loop, daemon=True)
    t.start()
    app.run(host="0.0.0.0", port=5050, debug=False)
