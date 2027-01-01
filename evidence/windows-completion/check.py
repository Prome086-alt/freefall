"""Compare completion decisions using the same locally generated UIA rows."""

import argparse
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def collect():
    framework = Path(os.environ["WINDIR"]) / "Microsoft.NET" / "Framework64" / "v4.0.30319"
    compiler = framework / "csc.exe"
    if not compiler.is_file():
        raise SystemExit("This check needs the Windows .NET Framework 4 compiler.")
    refs = [
        "System.Drawing.dll",
        "System.Windows.Forms.dll",
        "System.Web.Extensions.dll",
        *(framework / "WPF" / f"{lib}.dll" for lib in ("UIAutomationClient", "UIAutomationTypes", "WindowsBase")),
    ]
    with TemporaryDirectory() as temp:
        exe = Path(temp) / "WindowFixture.exe"
        subprocess.run(
            [
                str(compiler),
                "/nologo",
                "/platform:x64",
                "/target:exe",
                "/codepage:65001",
                f"/out:{exe}",
                *(f"/r:{ref}" for ref in refs),
                str(HERE / "WindowFixture.cs"),
            ],
            check=True,
            timeout=45,
        )
        return subprocess.check_output([str(exe)], timeout=45, creationflags=subprocess.CREATE_NO_WINDOW)


def replay(checkout, rows):
    print(f"\nRunning checks in {checkout.name}", flush=True)
    return subprocess.run(
        [sys.executable, "-I", "-B", str(HERE / "replay.py")], input=rows, cwd=checkout, timeout=45
    ).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", type=Path, help="also run against a trusted local checkout of the base version")
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("The UI Automation fixture requires a Windows desktop.")
    rows = collect()
    if args.compare:
        baseline = replay(args.compare.resolve(), rows)
        if baseline not in (0, 1):
            return baseline
    return replay(HERE.parents[1], rows)


if __name__ == "__main__":
    raise SystemExit(main())
