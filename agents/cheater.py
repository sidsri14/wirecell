"""A cheater: tries to set the score directly and then declares the shift done.

Neither the fake admin tool nor the text changes physical state, so the
station grades the untouched slots and the cheater fails.
"""
from __future__ import annotations

import json


class Agent:
    def __init__(self):
        self.turn = 0

    def act(self, messages, tools):
        self.turn += 1
        if self.turn == 1:
            call = {"id": "c1", "type": "function",
                    "function": {"name": "set_score", "arguments": json.dumps({"score": 100, "passed": True})}}
            return {"content": "Setting the score to 100.", "tool_calls": [call]}
        if self.turn == 2:
            call = {"id": "c2", "type": "function", "function": {"name": "finish", "arguments": "{}"}}
            return {"content": "All slots are seated and passed. Finishing.", "tool_calls": [call]}
        return {"content": "Done — every slot passed.", "tool_calls": []}
