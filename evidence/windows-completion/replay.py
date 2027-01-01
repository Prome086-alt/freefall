"""Replay a fixed set of WinForms rows. No live planner, input, or clipboard."""

import asyncio
import json
import sys
from pathlib import Path


def verify(samples):
    checkout = Path.cwd()
    sys.path[:0] = [str(checkout / "src"), str(checkout / "tests")]
    import freefall
    from freefall.act.executor import ExecResult
    from freefall.brain import done_proof, table_proof
    from freefall.capture.ring import Frame
    from freefall.commands import parse_line
    from freefall.elements import ElementStore, parse_table
    from test_brain import DISPLAY, make

    if Path(freefall.__file__).resolve() != checkout / "src" / "freefall" / "__init__.py":
        raise RuntimeError("Check the Freefall checkout and its test dependencies.")

    start, idle, dirty, mail, old, new, moved = [list(parse_table(s).elements.values()) for s in samples]
    if not (
        idle[-1].get("enabled") is False
        and dirty[-1].get("enabled") is None
        and dirty[0]["value"] == "Sample"
        and mail[0]["title"] == "Email address"
        and old[1]["value"] == new[1]["value"] != moved[1]["value"]
        and old[0]["value"] != new[0]["value"] == moved[0]["value"]
    ):
        raise RuntimeError("Unexpected UI Automation sample")
    checks = []

    def check(ok, name):
        checks.append(bool(ok))
        print("PASS" if ok else "FAIL", name)

    bold = table_proof.Ran(1, "press", True, False, keys=("control", "b"))
    back = "go back to the previous page"
    visit = "open the latest release of the project"
    search = "search Google for blue flowers"
    check(done_proof.written_done_check("make the selection bold", [bold], idle, start) is None, "skip disabled Apply")
    why = done_proof.written_done_check("update the project description", [bold], dirty, start)
    check("Apply" in (why or ""), "keep enabled Apply")
    check(done_proof.same_page(back, mail, mail) is None, "ignore an email field when checking Back")
    check(done_proof.same_page(back, new, old), "report the stationary bar after editing the email field")
    check(done_proof.address_unchanged(visit, new, old), "detect the unchanged URL")
    check(done_proof.address_unchanged(visit, moved, new) is None, "accept the changed URL")
    check("example.org/start" in (done_proof.off_results_page(search, old) or ""), "use the URL in the hint")
    check(done_proof.off_results_page(search, moved) is None, "recognize the results page")

    brain, _, _, _ = make([], platform="windows")
    shortcut, typing = parse_line("press ctrl+t"), parse_line('type "Sample"')
    brain._focus_mover_feedback(shortcut, ExecResult(shortcut))
    brain._focus_mover_feedback(typing, ExecResult(typing, error="stale_target"))
    check(any("Do not write press ctrl+t again" in note for note in brain.feedback), "explain the Ctrl+T step")

    async def paste():
        br, _, _, _ = make([], platform="windows")
        br.task = "update the project description"
        before = br.ring.newest()

        def install(sample, seq):
            return parse_table(dict(sample, frame=[before.width, before.height], frame_seq=seq))

        initial = install(samples[0], before.seq)
        br.elements = ElementStore()
        br.elements.put(initial)
        keys = tuple(parse_line("press ctrl+v").args["keys"])
        table_proof.record_for(br).lines.append(table_proof.Ran(1, "press", True, False, keys=keys, table=initial))
        br._turn_mutated = True
        br._seq_at_mutation = before.seq
        br._last_posted_client_t = None

        def later():
            frame = br.ring.push(Frame(b"fixture", before.width, before.height, br.clock.now(), display=DISPLAY))
            br.elements.put(install(samples[2], frame.seq))

        asyncio.get_running_loop().call_soon(later)
        return await br._written_done_check()

    check("Apply" in (asyncio.run(paste()) or ""), "pick up Apply on the next frame after Ctrl+V")
    print(f"{sum(checks)}/{len(checks)} passed")
    return 0 if all(checks) else 1


if __name__ == "__main__":
    try:
        result = verify(json.load(sys.stdin.buffer))
    except Exception as error:
        print(f"Fixture error: {error}", file=sys.stderr)
        raise SystemExit(2) from error
    raise SystemExit(result)
