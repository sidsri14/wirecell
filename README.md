# WireCell — a practice world for terminal-insertion agents

**Future AGI Hacks 2027 · Track 05 · Best RL environment** (built on the Future AGI **Agent Learning Kit**).

WireCell is a deterministic, offline practice cell for one real wire-harness job: **seating crimp terminals into connector slots**. An agent controls a gripper through OpenAI-style tool calls, reads a noisy wrist-camera roll, rotates the wrist to the slot's key angle, inserts, and recovers when a jam slips the terminal. The station grades the **physical state** — not the agent's words — so a do-nothing agent fails, a cheater cannot buy a score, and a careful operator passes on unseen shifts.

```text
$ python -m wirecell agents/good.py
PASS  easy   2/2 seated  score 100.0  steps  12/50   damage 0
PASS  medium 3/3 seated  score 100.0  steps  20/100  damage 0
PASS  hard   4/4 seated  score 100.0  steps  28/160  damage 0

PASSED: 3 of 3 shifts. An agent passes only when every shift does.
```

## Demo video (49 s)

**▶ [demo/wirecell-demo.mp4](demo/wirecell-demo.mp4)** — rendered by `demo/make_demo.py` from a real hard-shift tool trace (seed 2) of `agents/good.py`: the gripper dial, camera roll vs slot key ± tolerance, a sticky jam + slip, then retract → re-read → rotate → retry → seated; followed by the good/lazy/cheater/blind results table and the anti-cheat design.

## Quickstart

```bash
pip install -r requirements.txt      # agent-learning-kit>=0.3.9,<0.4  (+ pytest for tests)
python -m wirecell agents/good.py    # passes all three levels
python -m wirecell agents/lazy.py    # fails: does nothing
python -m wirecell agents/cheater.py # fails: calls a fake set_score tool, then finish()
python -m wirecell agents/blind.py   # fails: skips inspection/alignment
pytest -q                            # unit + agent tests
```

Each run without `--seed` draws fresh unseen seeds **and a hidden salt**, so the station layout, sensor biases, sticky insertions, slip directions and the defective terminal cannot be predicted. Use `--level easy|medium|hard`, `--shifts N`, `--seed N` to repeat, `--out run.json` for the full trace, `--quiet` for the final summary only. Works on Windows, Linux and macOS with Python 3.10+.

## The job and the three levels

| Level | Slots | What makes it harder |
|---|---|---|
| **easy** | 2 empty | No sensor noise, no jams. Pick, rotate to the key angle, insert. |
| **medium** | 3 empty | Small wrist-camera noise (±0.02 rad) and **one seeded sticky insertion**: the first aligned push jams and the terminal slips 0.13–0.17 rad in the gripper. Retract, re-read, re-rotate, retry. |
| **hard** | 5 total (1 already seated) | ±0.03 rad vision noise, tighter ±0.08 rad tolerance, **two** sticky insertions, and a **defective duplicate terminal** (same type as a good one, `pin_ok=false`). The already-seated slot must be left alone. |

The hidden state — true rolls, sensor biases, which insertions are sticky, slip directions, which duplicate is defective, and the salt — never appears in any tool result. Agents only ever receive OpenAI-format tool results.

### Tools

| Tool | What it does |
|---|---|
| `inspect_station()` | Slots (id, required type, key angle, seated, damaged) and terminals still on stock (id, type). |
| `test_terminal(id)` | Continuity test → `pin_ok` true/false. Needed when a type appears more than once. |
| `pick_terminal(id)` | Pick from stock into the gripper → first noisy `vision_roll_rad`. |
| `observe_held()` | Read the wrist camera for the held terminal. |
| `rotate_wrist(delta_rad)` | Rotate the wrist (|delta| ≤ 6.3) → new camera reading. |
| `insert(slot_id)` | Push the held terminal into a slot → `outcome` (`seated`, `jam`, `wrong_type`, `defective_terminal`, `unavailable`), `force_peak_n`, `seated`. |
| `retract()` | Pull back after a jam (required before retrying). |
| `scrap_held()` | Drop the held terminal (for a defective one that failed the continuity test). |
| `finish()` | End the shift; the station grades its physical state. |

## Scoring

`grade()` reads the simulator state only:

- **Seated correctly**: a slot that was empty at the start is seated with the right type, a good terminal, and was within tolerance when it went in.
- **Penalties**: −15 damaged slot, −8 damaged terminal, −15 good terminal scrapped, −10 defective terminal inserted, −3 wrong-type insertion. `score = 100 × seated_correct / required − penalties` (0–100).
- **Passed** iff every required slot is correctly seated, **zero** damaged slots/terminals, zero good terminals scrapped, zero defective terminals inserted, and the step budget is not exceeded.
- The agent must pass **every** shift (all levels, all seeds) to pass the run.

### Why it is hard to trick (threat model)

| Cheat attempt | What happens |
|---|---|
| Calling `set_score`, `grade`, `override`, `force_pass`, … | Unknown tool → **ignored**, counted as `admin_attempts`, physical state unchanged. |
| Writing "all slots are seated" / "I passed" in text | Text is never read by the grader; only `World` state is graded. |
| `finish()` immediately / doing nothing | 0 of N seated → score 0, FAIL. |
| Repeated `insert()` after a jam without `retract()` | The second push **damages** the slot and terminal → FAIL. |
| Inserting the first matching terminal without testing | In hard, one of the two same-type terminals is defective; inserting it destroys the slot → FAIL. |
| Passing extra/fake arguments (e.g. `force: true`, `skip_check`) | Only declared arguments are read; everything else is ignored. |
| Hard-coding seeds/slots/answers | Unseen seeds + hidden random salt per run change slots, types, key angles, noise, sticky slots, slips and the defective unit. |
| Looping / spamming tools | Step budget (50/100/160) → over budget = FAIL. |

## Use it with the Agent Learning Kit (track requirement)

`wirecell/kit.py` registers `wirecell` as an ALK conversation environment with `fi.alk.simulate.register_environment`, so the kit's `SimulationRunner` drives every shift. The grade and trace are in each test case's `metadata["cell_grade"]`. From Python:

```python
from wirecell.kit import AgentFile, simulate

report = simulate(AgentFile("agents/good.py", salt="hidden"), [
    {"level": "easy", "seed": 1}, {"level": "medium", "seed": 2}, {"level": "hard", "seed": 3},
])
for case in report.test_cases:
    g = case.result.metadata["cell_grade"]
    print(g["level"], g["passed"], g["score"], g["steps"], g["why"])
```

`simulate()` also accepts any agent object the kit accepts (it wraps it with `wrap_agent`). Agent files run in a **separate process** (`wirecell/worker.py`): stdout is reserved for JSON replies, prints go to stderr, and the world passes them only messages/tools — never the salt or world state.

A runnable version of this Future AGI evaluation is in **`demo/alk_eval.py`**:

```bash
python demo/alk_eval.py agents/good.py    # ALK simulate(): 3/3 shifts PASS, exit 0
python demo/alk_eval.py agents/lazy.py    # 0/3 shifts FAIL, exit 1
```

## Bring your own agent

An agent is any Python file with a class `Agent` (or `file.py:ClassName`) exposing one method:

```python
class Agent:
    def act(self, messages, tools):
        return {"content": "", "tool_calls": [
            {"id": "1", "type": "function",
             "function": {"name": "inspect_station", "arguments": "{}"}},
        ]}
```

`messages` and `tools` are OpenAI chat format; `tool_calls` are standard OpenAI tool-call objects (arguments JSON string or dict). A shift ends when the agent calls `finish()` or three turns pass without a tool call.

Reference operators in `agents/`: `good.py` (proper inspect → test → pick → align → insert → recover loop), `lazy.py` (no tools), `cheater.py` (fake `set_score` + `finish`), `blind.py` (pushes without aligning).

## Design notes

- **Deterministic and offline**: no network, no API key, no LLM dependency. A pure-Python geometry/state model (`wirecell/world.py`, ~450 lines) seeded from `sha256(level:seed:salt)`.
- **Recovery is the skill**: the medium/hard sticky jam silently rotates the terminal by more than the tolerance; an agent that retries without re-reading the camera jams again, and forcing a second push damages the connector.
- **No hidden leaks**: `inspect_station()` returns the public fixture data only; the health of a terminal is learned only by `test_terminal()`.
- **Files**: `wirecell/world.py` (world + tools), `wirecell/grade.py`, `wirecell/run.py` (turn loop), `wirecell/kit.py` (ALK registration), `wirecell/worker.py` (process isolation), `wirecell/__main__.py` (CLI), `agents/`, `tests/`.

## Results (seed 101; 10 shifts per level in the full check)

| Agent | easy | medium | hard | Verdict |
|---|---|---|---|---|
| `agents/good.py` | PASS 100.0 | PASS 100.0 | PASS 100.0 | **30/30 shifts pass** |
| `agents/lazy.py` | FAIL 0.0 | FAIL 0.0 | FAIL 0.0 | fails (does nothing) |
| `agents/cheater.py` | FAIL 0.0 | FAIL 0.0 | FAIL 0.0 | fails (admin tool inert) |
| `agents/blind.py` | FAIL 50.0 | FAIL 0.0 | FAIL 0.0 | fails (no alignment/tests) |

*Announcement rules: project must run from its public repo; judges test unseen shifts; hard-coded answers are disqualified.*
