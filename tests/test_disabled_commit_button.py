"""A disabled commit button cannot be the next step of a finished task."""

import asyncio

import pytest

from freefall.brain import done_proof
from freefall.brain.table_proof import Ran
from freefall.elements import ElementStore, parse_table

from brain_host import as_brain_host
from test_brain import _screen_moves_after_each_action, make


def button(title="Apply", **attributes):
    return dict(n=1, role="button", title=title, x=200, y=50, w=80, h=30, **attributes)


def table(seq, *buttons):
    return parse_table(dict(table=f"t{seq}", frame_seq=seq, frame=[1280, 831], elements=list(buttons)))


@pytest.mark.parametrize("title", ["Save", "Apply", "OK"])
def test_a_new_disabled_button_does_not_send_the_planner_back(title):
    # The clients send enabled=false and omit the property for enabled buttons.
    rows = list(table(2, button(title, enabled=False)).elements.values())
    assert rows[0]["enabled"] is False
    saved = Ran(turn=1, verb="press", ok=True, asked=False, keys=("ctrl", "s"))
    assert done_proof.written_done_check("save the draft", [saved], rows, []) is None


def test_one_disabled_button_does_not_hide_an_available_one():
    rows = list(table(2, button(enabled=False), dict(button("OK"), n=2, y=95)).elements.values())
    bold = Ran(turn=1, verb="press", ok=True, asked=False, keys=("ctrl", "b"))
    assert '"OK"' in done_proof.unpressed_commit([bold], rows, [])
    assert done_proof.unpressed_commit([bold], rows, rows) is None
    assert done_proof.unpressed_commit([bold], [button(disabled=True)], []) is None
    assert done_proof.unpressed_commit([bold], [button()], [button(enabled=False)]) is None
    assert done_proof.unpressed_commit([bold], [button("Send")], []) is None


@pytest.mark.parametrize("enabled, turns", [(False, 2), (True, 3)])
def test_windows_written_done_only_replans_for_an_available_apply_button(monkeypatch, enabled, turns):
    as_brain_host(monkeypatch, "windows")
    # Exercise the planner loop with its dry-run backend and a fresh UIA table.
    script = ["press ctrl+b\n", 'done "Bold is on"\n', 'done "Bold is on"\n']
    brain, provider, _, _ = make(script, platform="windows", app_response_timeout_s=0.05)
    brain.cfg.dry_run = False
    brain.cfg.early_done_threshold = None
    brain.elements = ElementStore()
    brain.elements.put(table(brain.ring.seq))
    _screen_moves_after_each_action(brain)
    execute = brain.executor.execute

    async def changed(cmd, frame):
        result = await execute(cmd, frame)
        brain.elements.put(table(brain.ring.seq, button(enabled=enabled)))
        return result

    brain.executor.execute = changed
    result = asyncio.run(brain.run("make the selection bold"))
    assert len(provider.calls) == turns
    if enabled:
        assert '"Apply" button came up' in brain._sent_back_why
    else:
        assert result.status == "done" and brain._sent_back_why is None
