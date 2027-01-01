"""Runs one agent file in its own process: turns arrive on stdin, replies leave on stdout."""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path


def load(spec: str):
    # Split an optional ":ClassName" suffix without breaking Windows paths
    # ("C:\\...\\agent.py[:Class]") whose drive letter contains a colon.
    path, sep, name = spec.rpartition(":")
    if not sep or not path or not Path(path).exists():
        path, name = spec, ""
    file = Path(path).resolve()
    sys.path[:0] = [str(file.parent.parent), str(file.parent)]
    module_spec = importlib.util.spec_from_file_location("submitted_agent", file)
    if module_spec is None or module_spec.loader is None:
        raise FileNotFoundError(f"cannot load agent file: {file}")
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    return getattr(module, name or "Agent")()


def main() -> None:
    replies = os.fdopen(os.dup(1), "w")
    os.dup2(2, 1)  # prints from the agent never pollute the reply channel
    agent = load(sys.argv[1])
    for line in sys.stdin:
        turn = json.loads(line)
        replies.write(json.dumps(agent.act(turn["messages"], turn["tools"])) + "\n")
        replies.flush()


if __name__ == "__main__":
    main()
