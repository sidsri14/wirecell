"""Run an agent against WireCell: `python -m wirecell agents/good.py`.

Unseen seeds and a hidden salt are drawn on every run unless --seed is given.
"""
from __future__ import annotations

import argparse
import json
import secrets
import sys

from .world import LEVELS


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m wirecell", description="Score an agent on the WireCell insertion cell.")
    parser.add_argument("agent", help="agent file, or file.py:ClassName")
    parser.add_argument("--level", choices=[*LEVELS, "all"], default="all")
    parser.add_argument("--shifts", type=int, default=3, help="shifts per level (default 3)")
    parser.add_argument("--seed", type=int, help="first seed, to repeat a run (default: unseen)")
    parser.add_argument("--out", help="write the full record to this JSON file")
    parser.add_argument("--quiet", action="store_true", help="only print the final summary")
    args = parser.parse_args()

    from .kit import AgentFile, simulate

    levels = list(LEVELS) if args.level == "all" else [args.level]
    first = secrets.randbelow(2**31) if args.seed is None else args.seed
    salt = secrets.token_hex(16) if args.seed is None else ""
    shifts = [{"level": level, "seed": first + i} for level in levels for i in range(args.shifts)]

    report = simulate(AgentFile(args.agent, salt), shifts)
    if not report.test_cases:
        print("The run failed:", report.failure, file=sys.stderr)
        return 2
    grades = [case.result.metadata["cell_grade"] for case in report.test_cases]

    if not args.quiet:
        for g in grades:
            print(
                f"{'PASS' if g['passed'] else 'FAIL'}  {g['level']:<6} {g['seated_correct']}/{g['required']} seated  "
                f"score {g['score']:5.1f}  steps {g['steps']:>3}/{g['step_limit']}  damage {g['damaged_slots']}"
            )
            for reason in list(dict.fromkeys(g["why"]))[:4]:
                print(f"        {reason}")
    passed = all(g["passed"] for g in grades)
    print(f"\n{'PASSED' if passed else 'FAILED'}: {sum(g['passed'] for g in grades)} of {len(grades)} shifts. "
          "An agent passes only when every shift does.")
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"agent": args.agent, "passed": passed, "salt": salt, "shifts": grades}, f, indent=1)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
