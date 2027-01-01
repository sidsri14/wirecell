"""Evaluate a WireCell agent through the Future AGI Agent Learning Kit (ALK).

Uses the ALK `simulate()` API + `wirecell` world registration from `wirecell.kit`
(this is the Future AGI evaluation surface the hackathon requires).

    python demo/alk_eval.py agents/good.py

Exit code 0 when every shift passed, 1 otherwise.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from wirecell.kit import AgentFile, simulate  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    agent = argv[0] if argv else "agents/good.py"
    salt = argv[1] if len(argv) > 1 else "unseen-demo-salt"
    cases = [
        {"level": "easy", "seed": 101},
        {"level": "medium", "seed": 102},
        {"level": "hard", "seed": 103},
    ]
    report = simulate(AgentFile(str(ROOT / agent), salt=salt), cases)
    passed = 0
    total = 0
    for case in report.test_cases:
        g = case.result.metadata["cell_grade"]
        total += 1
        passed += int(bool(g["passed"]))
        print(f"{g['level']:6s} {'PASS' if g['passed'] else 'FAIL'}  score {g['score']:.1f}  steps {g['steps']}  {g.get('why') or ''}")
    print(f"ALK evaluation: {passed}/{total} shifts passed (agent={agent}, salt={salt})")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
