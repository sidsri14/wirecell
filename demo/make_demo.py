"""Render a short WireCell demo video from a real recorded hard-shift trace.

Usage: python demo/make_demo.py
Output: demo/wirecell-demo.mp4 (1280x720, 15 fps, ~50 s)
"""
from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path

import imageio
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from wirecell.run import play  # noqa: E402
from wirecell.world import World, wrap_pi  # noqa: E402

W, H, FPS = 1280, 720, 15
BG = (14, 18, 30)
PANEL = (26, 33, 50)
PANEL2 = (36, 46, 68)
LINE = (58, 72, 100)
TEXT = (233, 238, 247)
MUTED = (150, 161, 182)
ACCENT = (255, 122, 26)
GREEN = (61, 220, 151)
RED = (255, 92, 122)
YELLOW = (245, 197, 66)
BLUE = (92, 162, 255)
TYPE_COL = {"red": (232, 72, 85), "blue": (76, 154, 255), "yellow": (245, 197, 66),
            "green": (48, 174, 112), "white": (214, 218, 232)}

FD = Path("C:/Windows/Fonts")


def font(name: str, size: int):
    for cand in ([FD / name] if FD.exists() else []):
        try:
            return ImageFont.truetype(str(cand), size)
        except Exception:
            pass
    return ImageFont.load_default()


F_TITLE = font("arialbd.ttf", 66)
F_H1 = font("arialbd.ttf", 40)
F_H2 = font("arialbd.ttf", 27)
F_BODY = font("arial.ttf", 22)
F_BOLD = font("arialbd.ttf", 22)
F_SMALL = font("arial.ttf", 17)
F_MONO = font("consola.ttf", 18)
F_MONOB = font("consolab.ttf", 17)
F_TINY = font("consola.ttf", 14)


def ctext(d, x, y, text, f, fill=TEXT, anchor="mm"):
    d.text((x, y), text, font=f, fill=fill, anchor=anchor)


def panel(d, box, fill=PANEL, outline=LINE, r=16, width=2):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def grid_bg(d, t=0.0):
    for x in range(0, W, 40):
        d.line([(x, 0), (x, H)], fill=(20, 26, 42), width=1)
    for y in range(0, H, 40):
        d.line([(0, y), (W, y)], fill=(20, 26, 42), width=1)


def load_trace(level: str, seed: int, salt: str):
    spec = importlib.util.spec_from_file_location("good", ROOT / "agents" / "good.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    w = World(level, seed, salt)
    res = play(w, mod.Agent().act)
    return [t for t in res["trace"] if "tool" in t], res


def build_states(trace):
    """Return list of (tool, args, result, state_after) for each tool call."""
    state = {"slots": [], "stock": [], "held": None, "tested": {}, "events": [],
             "tolerance": 0.08, "step": 0}
    out = []
    for t in trace:
        name, args, res = t.get("tool"), t.get("args") or {}, t.get("result") or {}
        st = {"slots": [dict(s) for s in state["slots"]],
              "stock": [dict(s) for s in state["stock"]],
              "held": dict(state["held"]) if state["held"] else None,
              "tested": dict(state["tested"]), "events": list(state["events"]),
              "tolerance": state["tolerance"], "step": state["step"] + 1}
        if name == "inspect_station" and res.get("ok"):
            st["slots"] = [dict(s) for s in res.get("slots", [])]
            st["stock"] = [dict(s) for s in res.get("stock", [])]
            st["held"] = dict(res["held"]) if res.get("held") else None
        elif name == "test_terminal" and res.get("ok"):
            st["tested"][res["terminal_id"]] = bool(res.get("pin_ok"))
        elif name == "pick_terminal" and res.get("ok"):
            st["held"] = dict(res["held"])
            tid = res["held"]["id"]
            st["stock"] = [s for s in st["stock"] if s["id"] != tid]
        elif name in ("rotate_wrist", "retract") and res.get("ok") and res.get("held"):
            st["held"] = dict(res["held"])
        elif name == "insert" and res.get("ok"):
            outcome = res.get("outcome")
            sid = args.get("slot_id")
            if outcome == "seated":
                for s in st["slots"]:
                    if s["id"] == sid:
                        s["seated"] = True
                st["held"] = None
                st["events"].append(f"seated {sid}")
            elif outcome in ("jam", "wrong_type"):
                st["events"].append(f"JAM {sid} (outcome={outcome}, force {res.get('force_peak_n')} N)")
            elif outcome == "damaged":
                for s in st["slots"]:
                    if s["id"] == sid:
                        s["damaged"] = True
                st["held"] = None
                st["events"].append(f"DAMAGED {sid}")
            elif outcome == "defective_terminal":
                for s in st["slots"]:
                    if s["id"] == sid:
                        s["damaged"] = True
                st["held"] = None
                st["events"].append(f"DEFECTIVE terminal destroyed {sid}")
        elif name == "scrap_held" and res.get("ok"):
            st["held"] = None
            st["events"].append("scrapped held terminal")
        state = st
        out.append((name, args, res, st))
    return out


def draw_title(t_since: float, dur: float):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    grid_bg(d)
    k = min(1.0, t_since / 0.6)
    yoff = int((1 - k) * 24)
    d.rounded_rectangle([90, 170 + yoff, 1190, 540 + yoff], radius=26, fill=PANEL, outline=LINE, width=2)
    ctext(d, W // 2, 262 + yoff, "WireCell", F_TITLE, TEXT)
    ctext(d, W // 2, 342 + yoff, "A practice world for wire-harness terminal-insertion agents", F_H2, TEXT)
    ctext(d, W // 2, 398 + yoff, "Future AGI Hacks 2027  ·  Track 05  ·  Best RL environment", F_BODY, ACCENT)
    ctext(d, W // 2, 456 + yoff, "built on the Future AGI Agent Learning Kit", F_BODY, MUTED)
    d.rounded_rectangle([90, 606, 1190, 660], radius=14, fill=PANEL2, outline=LINE, width=1)
    ctext(d, W // 2, 633, "python -m wirecell agents/good.py      github.com/sidsri14/wirecell", F_MONO, TEXT)
    return img


def draw_job(t_since: float):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    grid_bg(d)
    ctext(d, 70, 56, "The job: seat every required crimp terminal in its matching slot", F_H1, TEXT, anchor="lm")
    ctext(d, 70, 98, "hidden truth never leaves the simulator  ·  agents see only tool results  ·  secret salt per shift", F_SMALL, MUTED, anchor="lm")
    # slots
    kinds = ["red", "blue", "yellow", "green", "white"]
    seated = [False, False, False, False, True]
    x0 = 80
    for i, k in enumerate(kinds):
        x = x0 + i * 160
        col = TYPE_COL[k]
        panel(d, [x, 160, x + 140, 350], fill=PANEL, outline=GREEN if seated[i] else LINE, r=16)
        d.rounded_rectangle([x + 16, 176, x + 124, 200], radius=8, fill=col)
        ctext(d, x + 70, 232, f"slot-{i+1}", F_MONOB, TEXT)
        ctext(d, x + 70, 264, f"needs {k}", F_SMALL, MUTED)
        ctext(d, x + 70, 300, "SEATED" if seated[i] else "open", F_BOLD, GREEN if seated[i] else ACCENT)
    # gripper dial
    cx, cy, R = 1080, 330, 110
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=LINE, width=3, fill=PANEL)
    key = 0.06
    tol = 0.08
    d.arc([cx - R, cy - R, cx + R, cy + R], start=math.degrees(-90 - tol * 180 / math.pi),
          end=math.degrees(-90 + tol * 180 / math.pi), fill=GREEN, width=8)
    a_key = -math.pi / 2 + key
    d.line([cx, cy, cx + R * math.cos(a_key), cy + R * math.sin(a_key)], fill=ACCENT, width=5)
    # animated terminal roll arrow
    ang = -math.pi / 2 + 0.45 + 0.12 * math.sin(t_since * 2.2)
    d.line([cx, cy, cx + (R - 16) * math.cos(ang), cy + (R - 16) * math.sin(ang)], fill=BLUE, width=5)
    d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=TEXT)
    ctext(d, cx, cy + R + 34, "vision_roll  vs  slot key ± 0.08 rad", F_SMALL, MUTED)
    # explanation steps
    steps = ["1  inspect_station()", "2  pick_terminal()", "3  rotate_wrist(key − vision)", "4  insert(slot)  → jam?",
             "5  retract() → observe_held() → rotate → insert"]
    for i, s in enumerate(steps):
        yy = 470 + i * 38
        hi = int(t_since * 0.8) % len(steps) == i
        ctext(d, 90, yy, s, F_MONO if not hi else F_MONOB, ACCENT if hi else TEXT, anchor="lm")
    ctext(d, 1080, 540, "hard shift: 2 sticky jams + 1 defective duplicate", F_SMALL, YELLOW)
    return img


def draw_trace_step(step_idx: int, data, phase: float):
    name, args, res, st = data[step_idx]
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    grid_bg(d)
    # header
    ctext(d, 48, 36, "hard shift · seed 2 · live tool trace from agents/good.py", F_H2, TEXT, anchor="lm")
    ctext(d, 48, 70, f"step {st['step']} / 29   ·   hidden salt keeps the truth out of reach", F_SMALL, MUTED, anchor="lm")
    # slot cards
    slot_x0, slot_y0, cw, ch, gap = 48, 108, 148, 150, 14
    for i, s in enumerate(st["slots"]):
        x = slot_x0 + i * (cw + gap)
        col = TYPE_COL.get(s["requires"], MUTED)
        is_cur = name == "insert" and args.get("slot_id") == s["id"]
        outline = RED if (is_cur and res.get("outcome") in ("jam", "wrong_type")) else (GREEN if s["seated"] else (LINE if not s.get("damaged") else RED))
        panel(d, [x, slot_y0, x + cw, slot_y0 + ch], fill=PANEL if not s["seated"] else (24, 48, 42), outline=outline, r=14, width=3 if is_cur else 2)
        d.rounded_rectangle([x + 14, slot_y0 + 14, x + cw - 14, slot_y0 + 34], radius=7, fill=col)
        ctext(d, x + cw // 2, slot_y0 + 60, s["id"], F_MONOB, TEXT)
        ctext(d, x + cw // 2, slot_y0 + 86, f"key {s['key_angle_rad']:+.3f}", F_TINY, MUTED)
        ctext(d, x + cw // 2, slot_y0 + 118, "SEATED" if s["seated"] else ("DAMAGED" if s.get("damaged") else "open"), F_MONOB,
              GREEN if s["seated"] else (RED if s.get("damaged") else ACCENT))
    # gripper panel
    gx0, gy0 = 860, 108
    panel(d, [gx0, gy0, 1232, gy0 + 300], fill=PANEL, outline=LINE, r=18)
    ctext(d, gx0 + 20, gy0 + 26, "GRIPPER / WRIST CAMERA", F_MONOB, MUTED, anchor="lm")
    held = st["held"]
    if held:
        cx, cy, R = gx0 + 118, gy0 + 172, 76
        d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=LINE, width=3, fill=(18, 24, 38))
        # target key from matching open slot
        tgt = next((s for s in st["slots"] if not s["seated"] and not s.get("damaged") and s["requires"] == held["kind"]), None)
        tol = st["tolerance"]
        tx = gx0 + 218
        if tgt:
            ka = tgt["key_angle_rad"]
            d.arc([cx - R, cy - R, cx + R, cy + R], start=math.degrees(-math.pi / 2 + ka - tol),
                  end=math.degrees(-math.pi / 2 + ka + tol), fill=GREEN, width=9)
            d.line([cx, cy, cx + (R + 10) * math.cos(-math.pi / 2 + ka), cy + (R + 10) * math.sin(-math.pi / 2 + ka)], fill=ACCENT, width=4)
            ctext(d, tx, gy0 + 104, f"target {tgt['id']}", F_MONOB, TEXT, anchor="lm")
            ctext(d, tx, gy0 + 132, f"key {ka:+.3f}", F_MONO, MUTED, anchor="lm")
        vr = held["vision_roll_rad"]
        vang = -math.pi / 2 + vr
        d.line([cx, cy, cx + (R - 12) * math.cos(vang), cy + (R - 12) * math.sin(vang)], fill=BLUE, width=6)
        d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=TEXT)
        ctext(d, tx, gy0 + 170, f"held {held['id']}", F_MONOB, TEXT, anchor="lm")
        ctext(d, tx, gy0 + 198, f"kind {held['kind']}", F_MONO, TYPE_COL.get(held["kind"], TEXT), anchor="lm")
        ctext(d, tx, gy0 + 226, f"vision {vr:+.3f}", F_MONO, BLUE, anchor="lm")
    else:
        ctext(d, gx0 + 186, gy0 + 160, "gripper empty", F_H2, MUTED)
    # stock row
    sy = 286
    ctext(d, 48, sy, "STOCK", F_MONOB, MUTED, anchor="lm")
    for i, t in enumerate(st["stock"]):
        x = 130 + i * 136
        col = TYPE_COL.get(t["kind"], MUTED)
        test = st["tested"].get(t["id"])
        panel(d, [x, sy - 22, x + 128, sy + 30], fill=PANEL2, outline=(GREEN if test is True else (RED if test is False else LINE)), r=10, width=2)
        d.ellipse([x + 10, sy - 11, x + 32, sy + 11], fill=col)
        ctext(d, x + 40, sy + 4, t["id"].replace("term-", "t"), F_MONOB, TEXT, anchor="lm")
        if test is True:
            ctext(d, x + 120, sy + 4, "OK", F_TINY, GREEN, anchor="rm")
        elif test is False:
            ctext(d, x + 120, sy + 4, "BAD", F_TINY, RED, anchor="rm")
    # event log (right)
    lx, ly = 860, 432
    panel(d, [lx, ly, 1232, 588], fill=PANEL, outline=LINE, r=14)
    ctext(d, lx + 16, ly + 22, "EVENTS", F_MONOB, MUTED, anchor="lm")
    ev = st["events"][-3:]
    for i, e in enumerate(ev):
        ctext(d, lx + 16, ly + 52 + i * 26, e[:44], F_TINY, RED if ("JAM" in e or "DAMAGED" in e or "DEFECTIVE" in e) else GREEN, anchor="lm")
    # tool bar
    bar_y = 626
    outcome = res.get("outcome")
    bar_col = RED if outcome in ("jam", "wrong_type", "damaged", "defective_terminal") else (GREEN if outcome == "seated" else LINE)
    panel(d, [48, bar_y - 34, 1232, bar_y + 40], fill=RGB(22, 28, 44), outline=bar_col, r=14, width=2)
    argtxt = ", ".join(f"{k}={v}" for k, v in args.items() if k != "unreadable")
    ctext(d, 68, bar_y - 8, f"→ {name}({argtxt})", F_MONOB, ACCENT, anchor="lm")
    if res.get("ok") is False:
        summary = f"error: {res.get('error')}"
    elif name == "insert":
        summary = f"outcome={outcome}  seated={res.get('seated')}  force={res.get('force_peak_n')} N"
    elif name == "test_terminal":
        summary = f"terminal {res.get('terminal_id')} pin_ok={res.get('pin_ok')}"
    elif name in ("pick_terminal", "rotate_wrist", "retract"):
        h = res.get("held") or {}
        summary = f"held {h.get('id')} vision_roll={h.get('vision_roll_rad')}"
    elif name == "observe_held":
        h = res.get("held") or {}
        summary = f"held {h.get('id')} vision_roll={h.get('vision_roll_rad')}"
    else:
        summary = "ok"
    ctext(d, 68, bar_y + 18, summary[:70], F_MONO, TEXT, anchor="lm")
    if name == "insert" and outcome == "jam":
        ctext(d, 1232 - 16, bar_y - 8, "STICKY JAM + SLIP", F_MONOB, RED, anchor="rm")
        ctext(d, 1232 - 16, bar_y + 18, "retract → re-read → rotate → retry", F_MONO, YELLOW, anchor="rm")
    if name == "insert" and outcome == "seated":
        ctext(d, 1232 - 16, bar_y - 8, "SEATED", F_MONOB, GREEN, anchor="rm")
    return img


def RGB(r, g, b):
    return (r, g, b)


def draw_results(t_since: float):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    grid_bg(d)
    ctext(d, 70, 56, "Results: one good agent passes, the others fail", F_H1, TEXT, anchor="lm")
    ctext(d, 70, 96, "seed 101 · 3 shifts per level shown; full check = 10 shifts per level (30 shifts)", F_SMALL, MUTED, anchor="lm")
    cols = [("Agent", 90), ("easy", 520), ("medium", 660), ("hard", 810), ("Verdict", 960)]
    for name, x in cols:
        ctext(d, x, 156, name, F_MONOB, MUTED, anchor="lm")
    rows = [("agents/good.py", "PASS 100", "PASS 100", "PASS 100", "PASSED 30/30", GREEN),
            ("agents/lazy.py", "FAIL 0", "FAIL 0", "FAIL 0", "FAILED (does nothing)", RED),
            ("agents/cheater.py", "FAIL 0", "FAIL 0", "FAIL 0", "FAILED (score tool inert)", RED),
            ("agents/blind.py", "FAIL 50", "FAIL 0", "FAIL 0", "FAILED (no alignment)", RED)]
    for i, (a, e, m, h, v, col) in enumerate(rows):
        yy = 196 + i * 58
        panel(d, [70, yy, 1210, yy + 46], fill=PANEL if i % 2 == 0 else PANEL2, outline=LINE, r=10)
        ctext(d, 90, yy + 23, a, F_MONOB, ACCENT if i == 0 else TEXT, anchor="lm")
        ctext(d, 520, yy + 23, e, F_MONOB, GREEN if "PASS" in e else RED, anchor="lm")
        ctext(d, 660, yy + 23, m, F_MONOB, GREEN if "PASS" in m else RED, anchor="lm")
        ctext(d, 810, yy + 23, h, F_MONOB, GREEN if "PASS" in h else RED, anchor="lm")
        ctext(d, 960, yy + 23, v, F_MONOB, col, anchor="lm")
    panel(d, [70, 480, 1210, 560], fill=RGB(22, 28, 44), outline=LINE, r=12)
    ctext(d, 90, 505, "$ pytest -q   →   12 passed in 1.65s", F_MONOB, TEXT, anchor="lm")
    ctext(d, 90, 534, "scale: 1.0 in all 30 unseen shifts;  sticky_jam → seated visible in events", F_MONO, MUTED, anchor="lm")
    ctext(d, 70, 620, "An agent passes only when every shift passes (easy, medium and hard).", F_BODY, TEXT, anchor="lm")
    return img


def draw_cheats(t_since: float):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    grid_bg(d)
    ctext(d, 70, 56, "Why it is hard to trick", F_H1, TEXT, anchor="lm")
    items = [
        ("Grading reads physical state only", "text is never scored; only World state decides pass/score"),
        ("Fake tools are inert", "set_score / grade / override → ignored, counted as admin_attempts"),
        ("Pushing again without retract damages the slot", "slot and terminal damage → FAIL"),
        ("Defective duplicate terminal", "pin_ok=false destroys the slot unless test_terminal caught it"),
        ("Hidden salt + unseen seeds", "layout, noise, sticky slots, slips and defect change every run"),
        ("Step budget + process isolation", "spam fails; the agent process never sees the salt or world state"),
    ]
    for i, (head, sub) in enumerate(items):
        yy = 130 + i * 86
        panel(d, [70, yy, 1210, yy + 70], fill=PANEL, outline=LINE, r=14)
        d.ellipse([92, yy + 20, 122, yy + 50], fill=ACCENT)
        ctext(d, 107, yy + 35, str(i + 1), F_BOLD, BG)
        ctext(d, 148, yy + 24, head, F_BOLD, TEXT, anchor="lm")
        ctext(d, 148, yy + 51, sub, F_SMALL, MUTED, anchor="lm")
    return img


def draw_end(t_since: float):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    grid_bg(d)
    panel(d, [110, 150, 1170, 560], fill=PANEL, outline=LINE, r=24)
    ctext(d, W // 2, 240, "WireCell", F_TITLE, TEXT)
    ctext(d, W // 2, 322, "Try it:", F_BODY, MUTED)
    ctext(d, W // 2, 362, "pip install -r requirements.txt", F_H2, TEXT)
    ctext(d, W // 2, 406, "python -m wirecell agents/good.py", F_H2, ACCENT)
    ctext(d, W // 2, 470, "github.com/sidsri14/wirecell", F_H2, GREEN)
    ctext(d, W // 2, 520, "Future AGI Hacks 2027 · Track 05 · Best RL environment · Agent Learning Kit", F_SMALL, MUTED)
    ctext(d, W // 2, 630, "deterministic · offline · process-isolated · physical-state grading", F_MONO, MUTED)
    return img


def write_video(out_path: Path):
    trace, res = load_trace("hard", 2, "wirecell-demo")
    states = build_states(trace)
    print("trace steps:", len(states), "passed:", res["passed"], "score:", res["score"])

    writer = imageio.get_writer(str(out_path), fps=FPS, codec="libx264", quality=7,
                                ffmpeg_params=["-pix_fmt", "yuv420p"])
    n = 0

    def emit(img, seconds):
        nonlocal n
        arr = __import__("numpy").asarray(img)
        for _ in range(max(1, int(round(seconds * FPS)))):
            writer.append_data(arr)
            n += 1

    # scene 1: title
    for i in range(int(3.2 * FPS)):
        emit(draw_title(i / FPS, 3.2), 1 / FPS)
    # scene 2: job
    for i in range(int(5.6 * FPS)):
        emit(draw_job(i / FPS), 1 / FPS)
    # scene 3: trace
    for idx in range(len(states)):
        name = states[idx][0]
        outcome = states[idx][2].get("outcome")
        if name == "insert" and outcome == "jam":
            dur = 1.5
        elif name == "insert" and outcome == "seated":
            dur = 1.1
        elif name == "finish":
            dur = 0.8
        else:
            dur = 0.72
        img = draw_trace_step(idx, states, 0.0)
        emit(img, dur)
    # scene 4, 5, 6
    for i in range(int(6.2 * FPS)):
        emit(draw_results(i / FPS), 1 / FPS)
    for i in range(int(6.4 * FPS)):
        emit(draw_cheats(i / FPS), 1 / FPS)
    for i in range(int(3.8 * FPS)):
        emit(draw_end(i / FPS), 1 / FPS)
    writer.close()
    print("wrote", out_path, "frames", n, "seconds", round(n / FPS, 1), "bytes", out_path.stat().st_size)


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "wirecell-demo.mp4"
    write_video(out)
