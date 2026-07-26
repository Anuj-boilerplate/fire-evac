"""
mesh_net.py
-----------
ESP-NOW / BLE mesh network simulation with simulated packet loss & corruption.
"""
import random
import time

DROP_RATE = 0.05
CORRUPT_RATE = 0.03


class ESPNowStub:
    """Hardware stub matching ESP-NOW API for ESP32 MicroPython."""

    def __init__(self):
        self.active = True

    def send(self, peer_mac, message):
        return True

    def recv(self):
        return None


class MeshNet:
    """Mesh bus simulator handling peer-to-peer sensor vector broadcasts."""

    def __init__(self):
        self.log = []
        self.packets_sent = 0
        self.packets_dropped = 0
        self.packets_corrupted = 0
        self.espnow = ESPNowStub()

    def _format_time(self):
        t = time.localtime()
        h = str(t[3])
        if len(h) < 2:
            h = "0" + h
        m = str(t[4])
        if len(m) < 2:
            m = "0" + m
        s = str(t[5])
        if len(s) < 2:
            s = "0" + s
        return h + ":" + m + ":" + s

    def _record(self, msg):
        time_str = self._format_time()
        self.log.insert(0, "[" + time_str + "] " + str(msg))
        self.log = self.log[:40]

    def broadcast(self, sender_id, payload, receivers):
        """Simulate sending sensor payload to neighboring mesh nodes."""
        delivered = []
        for r in receivers:
            self.packets_sent += 1
            roll = random.random()
            if roll < DROP_RATE:
                self.packets_dropped += 1
                continue
            elif roll < DROP_RATE + CORRUPT_RATE:
                self.packets_corrupted += 1
                self._record("CORRUPT payload " + str(sender_id) + "->" + str(r) + " discarded (checksum fail)")
                continue
            self.espnow.send(r, payload)
            delivered.append(r)
        return delivered

    def stats(self):
        total = max(1, self.packets_sent)
        return {
            "sent": self.packets_sent,
            "dropped": self.packets_dropped,
            "corrupted": self.packets_corrupted,
            "drop_pct": round(100.0 * self.packets_dropped / total, 2),
            "corrupt_pct": round(100.0 * self.packets_corrupted / total, 2),
        }
