"""Prestarted, read-only Windows scheduling samples for selected untimed diagnostics.

The PowerShell child observes only the supplied solver PID. Its buffered trace
stays private. The solver itself never waits on this observer.
"""

import subprocess
from pathlib import Path


def enabled(label, profile):
    return (
        label == "wait-ready"
        or profile == "admission"
        or profile.startswith("lock-")
        or profile.startswith("audit-mapped-twice-refine")
        or label.startswith("audit-mapped-coverage-")
    )


def start(pid, out):
    script = (Path(__file__).parent / "thread-state.ps1").read_text(encoding="utf-8-sig")
    with (
        (out / "native-states.txt").open("wb") as output,
        (out / "native-stderr.txt").open("wb") as err,
    ):
        return subprocess.Popen(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                f"$MeasuredId={int(pid)}\n" + script,
            ],
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=err,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )


def finish(helper, out):
    if helper is None:
        return
    try:
        rc = helper.wait(timeout=20)
    except subprocess.TimeoutExpired:
        helper.terminate()
        helper.wait(timeout=5)
        raise
    if rc or not (out / "native-states.txt").stat().st_size:
        raise RuntimeError(
            f"Windows thread-state observer failed ({rc}). Inspect native-stderr.txt."
        )
