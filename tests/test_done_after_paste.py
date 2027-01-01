"""A paste and done can arrive in the same turn, ahead of the UI update."""

import asyncio

import pytest

from freefall.brain import table_proof
from freefall.capture.ring import Frame
from freefall.commands import parse_line
from freefall.elements import ElementStore

from brain_host import as_brain_host
from test_brain import DISPLAY, make
from test_elements import table


def check(monkeypatch, platform, chord, *, ok=True):
    as_brain_host(monkeypatch, platform)
    brain, *_ = make([], platform=platform)
    brain.task = "update the project description"
    before = brain.ring.newest()
    size = (before.width, before.height)
    field = dict(n=1, role="field", title="Description", x=4, y=4, w=200, h=40)
    start = table(field, seq=before.seq, size=size)
    brain.elements = ElementStore()
    brain.elements.put(start)
    keys = tuple(parse_line(f"press {chord}").args["keys"])
    line = table_proof.Ran(1, "press", ok, False, keys=keys, table=start)
    table_proof.record_for(brain).lines.append(line)
    brain._turn_mutated = True
    brain._seq_at_mutation = before.seq
    brain._last_posted_client_t = None

    def refresh():
        frame = brain.ring.push(Frame(b"updated", *size, brain.clock.now(), display=DISPLAY))
        apply = dict(n=2, role="button", title="Apply", x=4, y=60, w=80, h=24)
        brain.elements.put(table(dict(field, value="Sample"), apply, table="t2", seq=frame.seq, size=size))

    async def run():
        asyncio.get_running_loop().call_soon(refresh)
        return await brain._written_done_check()

    return asyncio.run(run())


@pytest.mark.parametrize(
    "platform, chord",
    [("windows", "ctrl+v"), ("windows", "ctrl+shift+v"), ("linux", "control+v"), ("macos", "cmd+v")],
)
def test_a_paste_checks_the_newly_visible_apply_button(monkeypatch, platform, chord):
    assert '"Apply" button came up' in (check(monkeypatch, platform, chord) or "")


def test_no_extra_wait_for_an_unrelated_key_or_a_failed_paste(monkeypatch):
    assert check(monkeypatch, "windows", "ctrl+b") is None
    assert check(monkeypatch, "windows", "ctrl+v", ok=False) is None
