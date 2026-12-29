"""Check the cold MCP path with in-memory transport and mocked desktop setup.
Run from a Freefall checkout with its Python test dependencies.
"""

import asyncio
import sys
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

sys.path.insert(0, str(Path.cwd() / "src"))
from mcp.shared.memory import create_connected_server_and_client_session

from freefall.config import Config
from freefall.mcp import Bridge, build
from freefall.tasks import queue

ALL_DONE = "- [x] Read notes\n- [X] Compare drafts"
OPEN = "- [x] Read notes\n- [ ] Compare drafts"
UNAVAILABLE = "test backend unavailable"


async def check(text, *, available):
    cfg = Config(provider="fake", decider="fake")
    bridge = Bridge()
    backend = Mock(side_effect=None if available else ValueError(UNAVAILABLE))
    with (
        patch("freefall.mcp.load_config", return_value=cfg),
        patch("freefall.mcp.socket_path", return_value="unused"),
        patch.object(Bridge, "_open_windows", AsyncMock(return_value=None)),
        patch.object(Bridge, "_open_unix", AsyncMock(return_value=None)),
        patch("freefall.capture.backends.make_backend", backend),
        patch("freefall.capture.displays.pick_display") as display,
        patch("freefall.capture.capturer.Capturer") as worker,
    ):
        async with create_connected_server_and_client_session(build(bridge)) as client:
            result = await client.call_tool("freefall_run_task", {"text": text, "mode": "dry-run"})
            assert result.isError
            message = " ".join(part.text for part in result.content if hasattr(part, "text"))
            reason = next((r for r in (UNAVAILABLE, queue.ALL_CHECKED) if r in message), None)
            assert reason, "unexpected MCP response"
            assert not await bridge.call("tasks")
            retained = bridge.local.capture is not None
            counts = backend.call_count, display.call_count, worker.return_value.start.call_count
            return counts, retained, reason


async def main():
    assert queue.split(ALL_DONE).items == []
    assert len(queue.split(OPEN).items) == 1
    print("Rows | backend, display, start calls | mock retained | tool error")
    for text, available in ((ALL_DONE, True), (ALL_DONE, False), (OPEN, False)):
        counts, retained, reason = await check(text, available=available)
        kind = "all done" if text == ALL_DONE else "one open"
        label = "available" if available else "unavailable"
        print(f"{kind}, {label} | {counts} | {retained} | {reason}")


if __name__ == "__main__":
    asyncio.run(main())
