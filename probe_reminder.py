"""Check the day and the title of synthetic reminders, independent of today's date."""

import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "src"))

from freefall.brain import done_state as state


def main():
    task = "Remind me the day after tomorrow at 9 am to call mum"
    title_first = "Remind me to call mum the day after tomorrow at 9 am"
    monday = date(2026, 12, 28)
    print("Parsed day |", state.asked_day(task))
    print(
        "Title words, title-first request |",
        " ".join(state.reminder_words(title_first)),
    )

    def rows(day):
        return [
            {
                "role": "AXCell",
                "label": f"Incomplete, call mum, Reminders, {day} at 9:00 AM",
            }
        ]

    print(
        "Tomorrow row, date-first request |",
        state.against_task(task, rows("Tomorrow")) or "no contradiction",
    )
    why = state.reminder_wrong_day(task, rows("Wednesday"), monday)
    print("Wednesday row, Monday start |", why or "no contradiction")
    days = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
    # A full week spanning New Year, at every possible displayed weekday.
    matches = 0
    for i in range(7):
        today = monday + timedelta(days=i)
        for j, day in enumerate(days):
            why = state.reminder_wrong_day(task, rows(day), today)
            matches += (why is None) == (j == (i + 2) % 7)
    print(f"7 start days x 7 visible weekdays | {matches}/49 expected day checks")


if __name__ == "__main__":
    main()
