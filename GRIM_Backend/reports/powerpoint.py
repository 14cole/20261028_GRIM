"""Load pywin32, the library that controls PowerPoint, where there is one."""

from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any


def load_pywin32(attempts: int = 5) -> tuple[Any, Any, str]:
    """Return ``pythoncom``, ``win32com`` and "", or None, None and the reason.

    pywin32 reads a small file in the temporary folder while it is imported,
    and writes a new one if there is none. A damaged file, left by a power cut
    or a full disk, would stop that import, and GRIM with it, on every start.
    The file is also empty for a moment while another program writes it.
    """

    try:
        import pythoncom
        import win32com
    except ImportError:  # normal outside Windows
        return None, None, "pywin32 is not installed. Run: python -m pip install pywin32"

    problem = ""
    for attempt in range(attempts):
        if attempt:
            time.sleep(0.1)
        try:
            import win32com.client
        except Exception as exc:
            problem = f"{type(exc).__name__}: {exc}"
        else:
            return pythoncom, win32com, ""
        try:
            Path(win32com.__gen_path__, "dicts.dat").unlink()
        except OSError:
            pass  # there is none, or another program is writing it
        # Python keeps the parts that did load. Start over with all of them.
        for name in [name for name in sys.modules if name.startswith("win32com.client")]:
            del sys.modules[name]
    return None, None, f"pywin32 could not be loaded ({problem}). Restart GRIM to try again."


pythoncom, win32com, pywin32_problem = load_pywin32()
