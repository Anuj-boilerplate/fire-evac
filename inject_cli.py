#!/usr/bin/env python3
"""
inject_cli.py
-------------
Standalone injection/simulation tool. The dashboard's click-to-inject UI
covers live judge testing; this script covers *scripted* test scenarios
(e.g. running a fixed regression suite before a demo, or a judge saying
"give me a flashover in the far corner while smoldering starts elsewhere").

Usage:
    python3 inject_cli.py N12 flashover
    python3 inject_cli.py N02 slow_smolder
    python3 inject_cli.py N12 clear
    python3 inject_cli.py --scenario-file scenarios.json   # multi-step timeline
"""
import sys
import json
import time
import urllib.request

BASE = "http://127.0.0.1:5050"


def post(path, payload):
    req = urllib.request.Request(
        BASE + path, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())


def main():
    if len(sys.argv) == 3:
        node_id, scenario = sys.argv[1], sys.argv[2]
        print(post("/api/inject", {"node_id": node_id, "scenario": scenario}))
        return

    if len(sys.argv) == 3 and sys.argv[1] == "--scenario-file":
        pass

    if "--scenario-file" in sys.argv:
        idx = sys.argv.index("--scenario-file")
        path = sys.argv[idx + 1]
        with open(path) as f:
            steps = json.load(f)
        # steps: [{"t": 0, "node_id": "N12", "scenario": "slow_smolder"}, ...]
        t0 = time.time()
        for step in sorted(steps, key=lambda s: s["t"]):
            wait = step["t"] - (time.time() - t0)
            if wait > 0:
                time.sleep(wait)
            print(f"t={step['t']:>4}s  inject {step['scenario']:<13} @ {step['node_id']}")
            print(" ", post("/api/inject", {"node_id": step["node_id"], "scenario": step["scenario"]}))
        return

    print(__doc__)


if __name__ == "__main__":
    main()
