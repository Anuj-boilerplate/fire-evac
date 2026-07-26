"""
building.py
-----------
Building floor plan model (4x3 grid layout with 2 exits).
"""
from core.node import Node, AMBIENT_C


class Building:
    """Grid floor model: 4 columns x 3 rows of nodes with two exits."""

    def __init__(self):
        self.nodes = {}
        self.edges = {}
        self._build_grid()

    def _key(self, a, b):
        if a < b:
            return (a, b)
        return (b, a)

    def _build_grid(self, cols=4, rows=3):
        for y in range(rows):
            for x in range(cols):
                nid = "N" + str(y) + str(x)
                self.nodes[nid] = Node(nid=nid, x=x, y=y)

        # 4-neighbor grid, 10m segment distance
        for y in range(rows):
            for x in range(cols):
                nid = "N" + str(y) + str(x)
                if x + 1 < cols:
                    right_id = "N" + str(y) + str(x + 1)
                    self.edges[self._key(nid, right_id)] = 10.0
                if y + 1 < rows:
                    down_id = "N" + str(y + 1) + str(x)
                    self.edges[self._key(nid, down_id)] = 10.0

        # Designated exit nodes
        self.nodes["N00"].is_exit = True
        exit_corner = "N" + str(rows - 1) + str(cols - 1)
        self.nodes[exit_corner].is_exit = True

        # Default room occupancy load
        for nid in self.nodes:
            if not self.nodes[nid].is_exit:
                self.nodes[nid].occupancy = 3

    def neighbors(self, nid):
        out = []
        for edge_key, dist in self.edges.items():
            a, b = edge_key
            if a == nid:
                out.append((b, dist))
            elif b == nid:
                out.append((a, dist))
        return out

    def apply_decay(self, dt):
        """Sensors decay back to ambient when scenarios are clear."""
        for node in self.nodes.values():
            if node.scenario == "clear":
                node.temp_c += (AMBIENT_C - node.temp_c) * min(1.0, dt * 0.5)
                node.smoke_ppm += (0.0 - node.smoke_ppm) * min(1.0, dt * 0.5)
                if node.temp_c < AMBIENT_C + 0.1:
                    node.flame = False
