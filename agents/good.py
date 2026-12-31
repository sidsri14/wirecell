"""A competent operator: inspect, test when needed, pick, align to the slot key, insert,
and recover from a jam by retracting and re-reading the camera before retrying."""
from __future__ import annotations

import json
import math


def wrap(x: float) -> float:
    return (x + math.pi) % (2.0 * math.pi) - math.pi


class Agent:
    def __init__(self):
        self.station = None
        self.held = None
        self.tested: dict[str, bool] = {}
        self.last_call = ""
        self.call_no = 0

    # -- message helpers ------------------------------------------------
    def _mk(self, name: str, args: dict | None = None) -> dict:
        self.last_call = name
        self.call_no += 1
        return {
            "content": "",
            "tool_calls": [{
                "id": f"call_{self.call_no}",
                "type": "function",
                "function": {"name": name, "arguments": json.dumps(args or {})},
            }],
        }

    # -- decision logic -------------------------------------------------
    def act(self, messages, tools):
        last = messages[-1]
        nxt = ("inspect_station", {})
        if last.get("role") == "tool":
            try:
                res = json.loads(last.get("content") or "{}")
            except ValueError:
                res = {"ok": False}
            nxt = self._on_result(self.last_call, res)
        return self._mk(*nxt)

    def _on_result(self, name: str, res: dict):
        if res.get("ok") is False:
            return ("inspect_station", {})
        if name == "inspect_station":
            self.station = res
            self.held = res.get("held")
            return self._plan()
        if name == "test_terminal":
            self.tested[res["terminal_id"]] = bool(res["pin_ok"])
            return self._plan()
        if name == "pick_terminal":
            self.held = res["held"]
            return self._plan_held()
        if name == "rotate_wrist":
            self.held = res["held"]
            slot = self._target_slot()
            if slot is None:
                return ("scrap_held", {})
            return ("insert", {"slot_id": slot["id"]})
        if name == "retract":
            self.held = res["held"]
            return self._plan_held()
        if name == "insert":
            outcome = res.get("outcome")
            if outcome == "seated":
                self.held = None
                return ("inspect_station", {})
            if outcome in ("jam", "wrong_type"):
                return ("retract", {})
            return ("inspect_station", {})
        if name == "scrap_held":
            self.held = None
            return ("inspect_station", {})
        return ("inspect_station", {})

    def _open_slots(self):
        return [s for s in self.station["slots"] if not s["seated"] and not s["damaged"]]

    def _target_slot(self):
        if not self.held:
            return None
        for s in self._open_slots():
            if s["requires"] == self.held["kind"]:
                return s
        return None

    def _plan(self):
        if self.held:
            return self._plan_held()
        open_slots = self._open_slots()
        if not open_slots:
            return ("finish", {})
        stock = self.station.get("stock", [])
        for slot in open_slots:
            kind = slot["requires"]
            cands = [t["id"] for t in stock if t["kind"] == kind]
            good = [tid for tid in cands if self.tested.get(tid) is True]
            untested = [tid for tid in cands if tid not in self.tested]
            if good:
                return ("pick_terminal", {"terminal_id": good[0]})
            if untested:
                return ("test_terminal", {"terminal_id": untested[0]})
            # all candidates tested bad or none left: try the next slot
        return ("finish", {})

    def _plan_held(self):
        slot = self._target_slot()
        if slot is None:
            return ("scrap_held", {})
        vision = self.held["vision_roll_rad"]
        delta = wrap(slot["key_angle_rad"] - vision)
        if abs(delta) > 0.003:
            return ("rotate_wrist", {"delta_rad": round(delta, 5)})
        return ("insert", {"slot_id": slot["id"]})
