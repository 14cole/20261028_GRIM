# UPD-072: PySide6 6.12.1

GRIM uses PySide6 6.12.0 (the window library). The Assembly session asked for 6.12.1, because 6.12.0 can end GRIM without a word ("deallocating None") on Python 3.11.

**State: right outside Windows. On Windows, 6.12.0 should stay.** (Measured on Linux and Windows, not on macOS.)

| Installation | Linux, Python 3.11.18 | Windows Server 2022 and 2025, Python 3.11.9 |
|---|---|---|
| 6.12.0, fresh | loads, **loses 1,000 references** in 1,000 calls | loads, loses none |
| 6.12.1, fresh | loads, loses none | loads, loses none |
| 6.12.1 over 6.12.0, as `Setup_GRIM.bat` does it | loads, though `PySide6/__init__.py` is gone | **does not load**: "DLL load failed while importing QtCore" |
| the same, then `pip install --force-reinstall --no-deps PySide6_Essentials==6.12.1` | loads | loads |
| 6.12.0 taken out first, then 6.12.1 | loads | loads |

So the fault does not exist on Windows, and the update breaks an installation that is already there: GRIM no longer starts.

**Cause.** In 6.12.0 the packages `PySide6` and `PySide6_Essentials` both hold `PySide6/__init__.py`, which tells Windows where the libraries are. In 6.12.1 only `PySide6_Essentials` holds it. pip installs the new `PySide6_Essentials` first and takes out the old `PySide6` last, and the file with it.

**Proposed** in `requirements.txt`:

```
PySide6==6.12.0; sys_platform == "win32"
PySide6==6.12.1; sys_platform != "win32"
```

GRIM itself runs with a fresh 6.12.1 on Windows: 57 of 57 test files, 14 of 14 probes and 6,032 random actions, no error.

`in_place.py` makes these installations with pip and tries each of them. `requirements.diff` is the change to 6.12.1 for every system, for tests only.
