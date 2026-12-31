"""Render a 5-slide WireCell deck to docs/WireCell-slides.pdf (1280x720 pages)."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "WireCell-slides.pdf"
W, H = 1280, 720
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
TYPE_COL = {"red": (232, 72, 85), "blue": (76, 154, 255), "yellow": (245, 197, 66), "green": (48, 174, 112), "white": (214, 218, 232)}


def font(name, size):
    try:
        return ImageFont.truetype(str(Path("C:/Windows/Fonts") / name), size)
    except Exception:
        return ImageFont.load_default()


F_TITLE = font("arialbd.ttf", 56)
F_H1 = font("arialbd.ttf", 38)
F_H2 = font("arialbd.ttf", 26)
F_BODY = font("arial.ttf", 22)
F_BOLD = font("arialbd.ttf", 22)
F_SMALL = font("arial.ttf", 17)
F_MONO = font("consola.ttf", 18)
F_MONOB = font("consolab.ttf", 18)


def new_slide(title: str, kicker: str = ""):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for x in range(0, W, 40):
        d.line([(x, 0), (x, H)], fill=(20, 26, 42), width=1)
    for y in range(0, H, 40):
        d.line([(0, y), (W, y)], fill=(20, 26, 42), width=1)
    if kicker:
        d.text((60, 38), kicker, font=F_SMALL, fill=ACCENT)
        d.text((60, 60), title, font=F_H1, fill=TEXT)
    else:
        d.text((60, 50), title, font=F_TITLE, fill=TEXT)
    return img, d


def box(d, xy, fill=PANEL, outline=LINE, r=16, width=2):
    d.rounded_rectangle(xy, radius=r, fill=fill, outline=outline, width=width)


def bullet(d, x, y, head, sub="", col=TEXT):
    d.ellipse([x, y + 6, x + 12, y + 18], fill=ACCENT)
    d.text((x + 26, y), head, font=F_BOLD, fill=col)
    if sub:
        d.text((x + 26, y + 30), sub, font=F_SMALL, fill=MUTED)


slides = []

# 1. Title
img, d = new_slide("WireCell")
box(d, [90, 170, 1190, 560], fill=PANEL, r=26)
d.text((640, 250), "WireCell", font=font("arialbd.ttf", 74), fill=TEXT, anchor="mm")
d.text((640, 335), "A practice world for wire-harness terminal-insertion agents", font=F_H2, fill=TEXT, anchor="mm")
d.text((640, 400), "Future AGI Hacks 2027  ·  Track 05  ·  Best RL environment", font=F_BODY, fill=ACCENT, anchor="mm")
d.text((640, 455), "built on the Future AGI Agent Learning Kit  ·  pure Python · offline · deterministic", font=F_SMALL, fill=MUTED, anchor="mm")
d.text((640, 520), "github.com/sidsri14/wirecell", font=F_H2, fill=GREEN, anchor="mm")
slides.append(img)

# 2. The job & environment
img, d = new_slide("The job: seat every crimp terminal in its slot", "WIRECELL  /  ENVIRONMENT")
ks = ["red", "blue", "yellow", "green", "white"]
for i, k in enumerate(ks):
    x = 60 + i * 150
    seated = i == 4
    box(d, [x, 140, x + 132, 330], fill=PANEL, outline=GREEN if seated else LINE)
    d.rounded_rectangle([x + 14, 154, x + 118, 176], radius=7, fill=TYPE_COL[k])
    d.text((x + 66, 212), f"slot-{i+1}", font=F_MONOB, fill=TEXT, anchor="mm")
    d.text((x + 66, 250), "needs " + k, font=F_SMALL, fill=MUTED, anchor="mm")
    d.text((x + 66, 296), "SEATED" if seated else "open", font=F_MONOB, fill=GREEN if seated else ACCENT, anchor="mm")
box(d, [850, 140, 1220, 430], fill=PANEL)
d.text((870, 156), "TOOLS (OpenAI tool calls)", font=F_MONOB, fill=MUTED)
for i, t in enumerate(["inspect_station()", "test_terminal(id)", "pick_terminal(id)", "observe_held()", "rotate_wrist(delta)", "insert(slot)", "retract() / scrap_held()", "finish()"]):
    d.text((870, 194 + i * 28), t, font=F_MONO, fill=TEXT)
ys = 470
for i, (lvl, desc) in enumerate([
    ("easy", "2 slots · no noise · no jams"),
    ("medium", "3 slots · ±0.02 rad camera noise · 1 sticky insertion (jam + 0.13–0.17 rad slip)"),
    ("hard", "5 slots (1 pre-seated) · ±0.03 rad noise · 2 sticky jams · defective duplicate terminal (pin_ok=false)"),
]):
    box(d, [60, ys + i * 62, 1220, ys + i * 62 + 50], fill=PANEL2, r=10)
    d.text((82, ys + i * 62 + 12), lvl, font=F_MONOB, fill=ACCENT)
    d.text((190, ys + i * 62 + 13), desc, font=F_BODY, fill=TEXT)
slides.append(img)

# 3. Scoring & anti-cheat
img, d = new_slide("Scoring is physical; cheating has no surface", "WIRECELL  /  GRADING")
box(d, [60, 140, 620, 640], fill=PANEL)
d.text((84, 158), "GRADE FROM WORLD STATE ONLY", font=F_MONOB, fill=MUTED)
lines = [
    "score = 100 × seated_correct / required − penalties",
    "−15 damaged slot · −8 damaged terminal",
    "−15 good terminal scrapped · −10 defective inserted",
    "passed iff all required slots seated, zero damage,",
    "no defect inserted, steps <= 50 / 100 / 160",
    "result: good 30/30 PASS (score 100)",
    "lazy / cheater / blind agents: FAIL",
]
for i, t in enumerate(lines):
    d.text((84, 200 + i * 40), t, font=F_MONO, fill=TEXT if i < 5 else GREEN)
box(d, [660, 140, 1220, 640], fill=PANEL)
d.text((684, 158), "THREAT MODEL", font=F_MONOB, fill=MUTED)
threats = [
    ("fake tools (set_score/grade/override)", "ignored; counted as admin_attempts"),
    ("claims success in text", "text never scored"),
    ("insert again after jam without retract", "slot + terminal damaged → FAIL"),
    ("insert defective duplicate", "destroys slot → FAIL"),
    ("hard-coded seeds / answers", "hidden salt + unseen seeds change everything"),
    ("spam tools / loop", "step budget → over_budget = FAIL"),
    ("read hidden truth", "agent runs in separate process; only tool results"),
]
for i, (h, s) in enumerate(threats):
    d.text((684, 200 + i * 58), "× " + h, font=F_BOLD, fill=RED)
    d.text((710, 228 + i * 58), s, font=F_SMALL, fill=TEXT)
slides.append(img)

# 4. ALK integration & results
img, d = new_slide("Agent Learning Kit integration", "WIRECELL  /  ALK")
box(d, [60, 140, 720, 640], fill=PANEL)
d.text((84, 158), "PYTHON API", font=F_MONOB, fill=MUTED)
code = [
    "from wirecell.kit import AgentFile, simulate",
    "report = simulate(AgentFile('agents/good.py', salt), [",
    "  {'level': 'easy', 'seed': 1},",
    "  {'level': 'medium', 'seed': 2},",
    "  {'level': 'hard', 'seed': 3},   # unseen seeds",
    "])",
    "g = report.test_cases[0].result.metadata['cell_grade']",
    "print(g['level'], g['passed'], g['score'], g['steps'], g['why'])",
]
for i, t in enumerate(code):
    d.text((84, 200 + i * 32), t, font=F_MONO, fill=TEXT)
d.text((84, 500), "CLI", font=F_MONOB, fill=MUTED)
d.text((84, 530), "python -m wirecell agents/good.py", font=F_MONOB, fill=ACCENT)
d.text((84, 566), "pytest -q  →  12 passed", font=F_MONOB, fill=GREEN)
box(d, [760, 140, 1220, 640], fill=PANEL)
d.text((784, 158), "RESULTS (10 shifts / level)", font=F_MONOB, fill=MUTED)
rows = [("good.py", "30/30 PASS", GREEN), ("lazy.py", "FAIL", RED), ("cheater.py", "FAIL", RED), ("blind.py", "FAIL", RED)]
for i, (a, b, col) in enumerate(rows):
    d.text((784, 206 + i * 48), a, font=F_MONOB, fill=TEXT)
    d.text((980, 206 + i * 48), b, font=F_MONOB, fill=col)
d.text((784, 432), "demo video: demo/wirecell-demo.mp4", font=F_MONO, fill=ACCENT)
d.text((784, 470), "hot-shift trace (seed 2):", font=F_MONO, fill=MUTED)
d.text((784, 500), "sticky_jam → retract → re-read →", font=F_MONO, fill=TEXT)
d.text((784, 528), "rotate → insert → SEATED", font=F_MONO, fill=GREEN)
d.text((784, 580), "same job, 3 levels, 0 leaks", font=F_MONO, fill=MUTED)
slides.append(img)

# 5. Why it matters
img, d = new_slide("Why WireCell matters", "WIRECELL  /  IMPACT")
items = [
    ("Real factory job", "wire-harness terminal insertion: tiny parts, sub-mm alignment, terminals that roll between fingers"),
    ("Trains the skill that matters", "first-pass insertion success · cycle time · recovery from failed insertions"),
    ("No hardware risk", "agents fail safely in a deterministic simulator before touching a robot or a connector"),
    ("Impossible to game", "physical-state grading, inert admin tools, hidden salt, process isolation, step budgets"),
    ("Ready to extend", "easy/medium/hard shifts; add parallel stations, wire bending, force traces, hardware-in-the-loop replays"),
]
for i, (h, s) in enumerate(items):
    y = 150 + i * 96
    box(d, [60, y, 1220, y + 78], fill=PANEL, r=14)
    d.text((88, y + 16), h, font=F_H2, fill=TEXT)
    d.text((88, y + 48), s, font=F_SMALL, fill=MUTED)
d.text((60, 650), "github.com/sidsri14/wirecell  ·  Future AGI Hacks 2027 · Track 05 · Agent Learning Kit", font=F_MONO, fill=ACCENT)
slides.append(img)

OUT.parent.mkdir(parents=True, exist_ok=True)
slides[0].save(OUT, save_all=True, append_images=slides[1:], resolution=120.0)
for i, s in enumerate(slides, 1):
    s.save(ROOT / "docs" / f"slide_{i}.png")
print("wrote", OUT, OUT.stat().st_size, "bytes;", len(slides), "slides")
