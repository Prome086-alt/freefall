"""A successful Windows shortcut followed by a stale target in the same turn."""

import asyncio

import pytest

from freefall.act.executor import ExecResult
from freefall.brain import loop
from freefall.commands import parse_line

from brain_host import as_brain_host
from test_brain import _live

TYPE = 'type "Sample"'


@pytest.mark.parametrize("chord", ["ctrl+n", "ctrl+t", "ctrl+l", "control+t"])
def test_report_the_shortcut_without_an_explicit_focus_change(monkeypatch, chord):
    as_brain_host(monkeypatch, "windows")
    mover = f"press {chord}"
    brain, _, backend, _ = _live([f"{mover}\n{TYPE}\n", 'done "Typed"\n'], platform="windows")
    seen = []

    async def execute(cmd, frame):
        seen.append(cmd)
        return ExecResult(cmd, error="stale_target" if cmd.verb == "type" else None)

    brain.executor.execute = execute
    asyncio.run(brain.run("type Sample in the new field"))
    assert [cmd.verb for cmd in seen] == ["press", "type"]
    assert "control" in seen[0].args["keys"]
    assert not backend.posted
    assert loop.FOCUS_MOVER_FEEDBACK.format(line=TYPE, mover=mover) in brain.feedback


@pytest.mark.parametrize("chord", ["ctrl+b", "ctrl+shift+t", "win+l"])
def test_other_shortcuts_do_not_claim_a_focus_move(monkeypatch, chord):
    as_brain_host(monkeypatch, "windows")
    brain, *_ = _live([], platform="windows")
    assert not brain._opens_window(parse_line(f"press {chord}"))


@pytest.mark.parametrize("repeat", ["press control+t", "press Ctrl + T"])
def test_the_same_key_with_a_different_spelling_does_not_get_conflicting_advice(monkeypatch, repeat):
    as_brain_host(monkeypatch, "windows")
    brain, *_ = _live([], platform="windows")
    first, second = parse_line("press ctrl+t"), parse_line(repeat)
    brain._focus_mover_feedback(first, ExecResult(first))
    brain._focus_mover_feedback(second, ExecResult(second, error="stale_target"))
    assert brain.feedback == [loop.FOCUS_MOVER_SAME_KEY.format(line=second.raw)]
