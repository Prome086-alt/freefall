"""Verify title, day and time with synthetic reminder rows in both display orders."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "src"))

from freefall.brain import done_state as state

TASK = "Remind me to call mum tomorrow at 9 am"


def row(title, day, hour):
    return {
        "role": "AXCell",
        "label": f"Incomplete, {title}, Reminders, {day} at {hour}:00 AM",
    }


def main():
    wrong = row("Call mum", "Tomorrow", 10)
    for label, extra in (
        ("10 AM call alone", []),
        ("Add a 9 AM gym reminder", [row("Gym", "Tomorrow", 9)]),
        ("Add the same call at 9 AM today", [row("Call mum", "Today", 9)]),
        ("Add the requested 9 AM call tomorrow", [row("Call mum", "Tomorrow", 9)]),
    ):
        reason = state.against_task(TASK, [wrong, *extra])
        print(f"{label} | {'time mismatch' if reason else 'no contradiction'}")

    checks = 0
    passed = 0
    for first, name, day, second, reverse in product(
        (9, 10), ("Gym", "Call mum"), ("Today", "Tomorrow"), (9, 10), (True, False)
    ):
        rows = [row("Call mum", "Tomorrow", first), row(name, day, second)]
        expected = first == 9 or (name == "Call mum" and day == "Tomorrow" and second == 9)
        accepted = state.against_task(TASK, rows[::-1] if reverse else rows) is None
        passed += accepted == expected
        checks += 1
    print(f"Two reminders, both orders | {passed}/{checks} expected decisions")


if __name__ == "__main__":
    main()
