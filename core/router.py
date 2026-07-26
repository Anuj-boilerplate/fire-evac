"""
router.py
---------
Multi-source Dijkstra pathfinding engine and sensor fusion formula.
"""
import math
import time
import heapq
from core.node import AMBIENT_C, TEMP_SCALE, SMOKE_SCALE

K_T = 1.6
K_S = 1.3
K_O = 0.15            # Congestion weight per occupant
FLAME_PENALTY = 1000000.0


def get_perf_time():
    if hasattr(time, "perf_counter"):
        return time.perf_counter()
    elif hasattr(time, "ticks_ms"):
        return time.ticks_ms() / 1000.0
    return time.time()


def edge_cost(a, b, base_dist):
    """Exponential sensor-fusion cost formula incorporating thermal, particulate, flame, and occupancy factors."""
    t_diff_a = max(0.0, a.temp_c - AMBIENT_C)
    t_diff_b = max(0.0, b.temp_c - AMBIENT_C)
    t = max(t_diff_a, t_diff_b) / TEMP_SCALE
    s = max(a.smoke_ppm, b.smoke_ppm) / SMOKE_SCALE

    occ_penalty = 1.0 + K_O * (a.occupancy + b.occupancy)
    cost = base_dist * math.exp(K_T * t + K_S * s) * occ_penalty

    if a.flame or b.flame:
        cost *= FLAME_PENALTY

    return cost


class Router:
    """Multi-source Dijkstra router for computing optimal next-hop directions toward safe exits."""

    def __init__(self, building):
        self.b = building
        self.last_compute_ms = 0.0
        self.next_hop = {}
        self.dist = {}
        self.path_edges = set()

    def recompute(self):
        t0 = get_perf_time()
        b = self.b
        inf_val = float("inf")
        dist = {}
        next_hop = {}

        for nid in b.nodes:
            dist[nid] = inf_val
            next_hop[nid] = None

        pq = []
        for nid, n in b.nodes.items():
            if n.is_exit:
                dist[nid] = 0.0
                heapq.heappush(pq, (0.0, nid))

        visited = set()
        while pq:
            d, u = heapq.heappop(pq)
            if u in visited:
                continue
            visited.add(u)

            for v, base_dist in b.neighbors(u):
                if v in visited:
                    continue
                w = edge_cost(b.nodes[u], b.nodes[v], base_dist)
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd
                    next_hop[v] = u
                    heapq.heappush(pq, (nd, v))

        self.dist = dist
        self.next_hop = next_hop

        lit = set()
        for nid, n in b.nodes.items():
            if n.is_exit:
                continue
            cur = nid
            hops = 0
            while next_hop.get(cur) is not None and hops < len(b.nodes):
                nxt = next_hop[cur]
                if cur < nxt:
                    lit.add((cur, nxt))
                else:
                    lit.add((nxt, cur))
                cur = nxt
                hops += 1

        self.path_edges = lit
        self.last_compute_ms = (get_perf_time() - t0) * 1000.0
        return self.last_compute_ms
