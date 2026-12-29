"""Run from a Freefall checkout with the project test dependencies. Fake screen only."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "tests"))
sys.path.insert(0, str(Path.cwd() / "src"))

from freefall.brain import done_state as state
from test_done_state import run


def main():
    for wording, reading in (("twenty five", "4:58"), ("twenty-five", "24:58")):
        result, _, events = run([reading], minutes=wording)
        judgements = [f["ok"] for k, f in events if k == "done_state"]
        seconds = state.asked_duration(f"Set a timer for {wording} minutes")
        print(f"{wording} minutes | parsed {seconds} s | Clock {reading} | {result.status} | checks {len(judgements)}")

    # A separate oracle for the written numbers, never the parser's own tables.
    small = (
        "zero one two three four five six seven eight nine ten eleven twelve "
        "thirteen fourteen fifteen sixteen seventeen eighteen nineteen"
    ).split()
    tens = "zero ten twenty thirty forty fifty sixty seventy eighty ninety".split()
    checks = {}
    for n, sep, (unit, factor) in product(
        range(1, 100),
        (" ", "-", "\u2010", "\u2011"),
        (("second", 1), ("minute", 60), ("hour", 3600)),
    ):
        word = small[n] if n < 20 else tens[n // 10] + (sep + small[n % 10] if n % 10 else "")
        checks[f"Start a {word}-{unit} timer"] = n * factor
    passed = sum(state.asked_duration(task) == want for task, want in checks.items())
    print(f"Distinct 1-99 duration phrases | {passed}/{len(checks)} exact")


if __name__ == "__main__":
    main()
