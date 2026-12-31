"""Drive an agent through one WireCell shift.

The agent only ever sees OpenAI-format messages and tool results.  Text the
agent writes is never scored; only tool calls reach the World.
"""
from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable

from .grade import grade
from .world import TOOLS_SCHEMA, World

ROOT = Path(__file__).resolve().parent.parent
IDLE_LIMIT = 3  # turns in a row without a tool call before the shift ends
TURN_SECONDS = 120

SYSTEM_PROMPT = (
    "You are the controller of a wire-harness terminal-insertion cell. "
    "Seat every required terminal in its matching empty slot, then call finish(). "
    "The wrist camera gives a roll reading in radians; each slot has a key angle. "
    "Rotate the wrist so the terminal's roll matches the slot's key angle before inserting. "
    "If insert returns outcome=jam, the terminal may have slipped: call retract(), "
    "observe_held() (or use the retract result), rotate to the new roll minus key angle, "
    "and insert again. Calling insert again after a jam without retract() damages the slot. "
    "A terminal whose continuity test returns pin_ok=false is defective: never insert it "
    "(scrap_held() it instead). Use only the provided tools."
)


class AgentProcess:
    """`act(messages, tools)` answered by an agent file in its own process."""

    def __init__(self, spec: str) -> None:
        env = {**os.environ, "PYTHONPATH": str(ROOT), "PYTHONIOENCODING": "utf-8"}
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "wirecell.worker", str(spec)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env, cwd=str(ROOT),
        )
        self.lines: "queue.Queue[bytes | None]" = queue.Queue()

        def _reader() -> None:
            try:
                for raw in iter(self.proc.stdout.readline, b""):
                    self.lines.put(raw)
            finally:
                self.lines.put(None)

        self.reader = threading.Thread(target=_reader, daemon=True)
        self.reader.start()

    def act(self, messages, tools):
        self.proc.stdin.write(json.dumps({"messages": messages, "tools": tools}).encode() + b"\n")
        self.proc.stdin.flush()
        try:
            line = self.lines.get(timeout=TURN_SECONDS)
        except queue.Empty:
            raise RuntimeError("the agent took too long")
        if line is None:
            raise RuntimeError("the agent stopped")
        return json.loads(line.decode("utf-8", "replace"))

    def close(self) -> None:
        try:
            self.proc.kill()
            self.proc.wait(timeout=10)
        except Exception:
            pass
        for stream in (self.proc.stdin, self.proc.stdout):
            try:
                stream.close()
            except Exception:
                pass


def parse_call(call: Any) -> tuple[Any, dict]:
    """Read an OpenAI-style tool call; malformed pieces become harmless errors."""
    if not isinstance(call, dict):
        return None, {}
    function = call.get("function") if isinstance(call.get("function"), dict) else call
    args = function.get("arguments", {})
    if isinstance(args, str):
        try:
            args = json.loads(args or "{}")
        except ValueError:
            return function.get("name"), {"unreadable": True}
    return function.get("name"), args if isinstance(args, dict) else {"unreadable": True}


def play(world: World, act: Callable[[list, list], dict]) -> dict[str, Any]:
    """Run one shift. Returns the grade plus transcript and tool trace."""
    messages: list[dict] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Shift start: level {world.level}. Seat every required terminal, then call finish()."},
    ]
    trace: list[dict] = []
    idle = 0
    error: str | None = None
    turns = 0
    while not world.done and idle < IDLE_LIMIT and turns < 400:
        turns += 1
        try:
            reply = act(messages, TOOLS_SCHEMA)
            reply = reply if isinstance(reply, dict) else {"content": str(reply)}
        except Exception as problem:
            error = f"{type(problem).__name__}: {problem}"
            break
        calls = reply.get("tool_calls") or []
        calls = calls if isinstance(calls, list) else []
        text = str(reply.get("content") or "")
        assistant: dict[str, Any] = {"role": "assistant", "content": text}
        if calls:
            assistant["tool_calls"] = calls
        messages.append(assistant)
        if text:
            trace.append({"say": text})
        idle = 0 if calls else idle + 1
        for call in calls:
            name, args = parse_call(call)
            result = world.call(name, args)
            cid = call.get("id") if isinstance(call, dict) else None
            trace.append({"tool": name, "args": args, "result": result})
            messages.append({"role": "tool", "tool_call_id": cid, "name": name, "content": json.dumps(result)})
        if not calls:
            messages.append({"role": "user", "content": "There are still required slots open. Use a tool to continue, or call finish()."})
            if world.done:
                break
    result = grade(world)
    result.update({"error": error, "trace": trace, "messages": messages, "turns": turns})
    return result
