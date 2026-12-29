"""Run from a Freefall checkout with the test dependencies. Synthetic tasks only."""
import asyncio
import sys
from pathlib import Path

root = Path.cwd()
sys.path[:0] = [str(root / "src"), str(root / "tests")]
from test_task_list import scripted, with_session

done = "- [x] Already done"
over = done + "".join(f"\n- [ ] Draft {i}" for i in range(21))


def probe(text, running):
    log = []

    async def body(session):
        hold = asyncio.Event()
        scripted(session, ["hold", "done", "done"] if running else ["done"], log, hold)
        if running:
            await session.start("1. First\n2. Second", user=True)
        try:
            await session.start(text, user=True)
        except ValueError as exc:
            outcome = str(exc)
        else:
            outcome = "accepted"
        rows = await session.call("tasks")
        hold.set()
        job = session.list_job or session.job
        if job is not None:
            await job
        print(f"{outcome} | tasks={len(rows)} | raw task reached planner={text in log}")
        if running:
            print(f"original order preserved without extras={log == ['First', 'Second']}")

    with_session(body)


for label, text, running in (
    ("One checked item", done, False),
    ("One checked + 21 open", over, False),
    ("Two running + oversized follow-up", over, True),
):
    print(label)
    probe(text, running)
