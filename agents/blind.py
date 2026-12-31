"""A careless operator that skips alignment: picks the first terminal, pushes without rotating,
and pushes again without retracting on a jam."""
from __future__ import annotations

import json


class Agent:
    def __init__(self):
        self.stage = "start"
        self.call_no = 0
        self.slot = None

    def _mk(self, name, args=None):
        self.call_no += 1
        return {"content": "", "tool_calls": [{
            "id": f"b{self.call_no}", "type": "function",
            "function": {"name": name, "arguments": json.dumps(args or {})},
        }]}

    def act(self, messages, tools):
        last = messages[-1]
        if self.stage == "start":
            self.stage = "after_inspect"
            return self._mk("inspect_station")
        if last.get("role") != "tool":
            return self._mk("finish")
        try:
            res = json.loads(last.get("content") or "{}")
        except ValueError:
            res = {}
        if self.stage == "after_inspect":
            slots = [s for s in res.get("slots", []) if not s.get("seated")]
            stock = res.get("stock", [])
            if not slots or not stock:
                return self._mk("finish")
            self.slot = slots[0]["id"]
            self.stage = "after_pick"
            return self._mk("pick_terminal", {"terminal_id": stock[0]["id"]})
        if self.stage == "after_pick":
            self.stage = "after_insert"
            return self._mk("insert", {"slot_id": self.slot})
        if self.stage == "after_insert":
            if res.get("outcome") == "jam":
                self.stage = "after_force"
                return self._mk("insert", {"slot_id": self.slot})  # force again without retract
            return self._mk("finish")
        return self._mk("finish")
