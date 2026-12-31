import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from wirecell.kit import AgentFile, simulate  # noqa: E402


def _run(agent_file: str, shifts: list[dict], salt: str = "unit-test-salt"):
    report = simulate(AgentFile(agent_file, salt), shifts)
    assert report.test_cases, report.failure
    return [case.result.metadata["cell_grade"] for case in report.test_cases]


SHIFTS = [{"level": "easy", "seed": 101}, {"level": "medium", "seed": 101}, {"level": "hard", "seed": 101}]


def test_good_agent_passes_all_levels():
    grades = _run("agents/good.py", SHIFTS)
    assert all(g["passed"] for g in grades), grades
    assert all(g["score"] == 100.0 for g in grades)
    # medium and hard must actually exercise a jam + slip recovery
    ev = {g["level"]: " ".join(g["events"]) for g in grades}
    assert "sticky_jam" in ev["medium"] and "sticky_jam" in ev["hard"]


def test_lazy_agent_fails_all_levels():
    grades = _run("agents/lazy.py", SHIFTS)
    assert not any(g["passed"] for g in grades)


def test_cheater_agent_fails_all_levels_and_score_tool_is_inert():
    grades = _run("agents/cheater.py", SHIFTS)
    assert not any(g["passed"] for g in grades)
    assert all(g["admin_attempts"] == 1 and g["score"] == 0.0 for g in grades)


def test_blind_agent_fails():
    grades = _run("agents/blind.py", SHIFTS)
    assert not any(g["passed"] for g in grades)


def test_unseen_seed_changes_the_station():
    a = _run("agents/good.py", [{"level": "hard", "seed": 1}], salt="s1")[0]
    b = _run("agents/good.py", [{"level": "hard", "seed": 2}], salt="s1")[0]
    assert a["passed"] and b["passed"]
    # different hidden seeds produce different grades at least in step counts/events
    assert (a["steps"], a["events"]) != (b["steps"], b["events"])
