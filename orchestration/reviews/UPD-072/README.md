# UPD-072: PySide6 6.12.0 on Windows as before, 6.11.1 on other systems

Commit `55bd3381` of the Assembly session. PySide6 is the window library of GRIM. On Linux with Python 3.11, version 6.12.0 can end GRIM without a word ("deallocating None") after long use. The first proposal was 6.12.1 for every system.

**State: right.**

| Installation | Linux, Python 3.11.18 | Windows Server 2022 and 2025, Python 3.11.9 |
|---|---|---|
| 6.12.0, fresh | Loads, **loses 1,000 references** in 1,000 calls | Loads, loses none |
| 6.12.1, fresh | Loads, loses none | Loads, loses none |
| **6.12.1 over 6.12.0**, as Setup does it | **GRIM does not start**: Matplotlib finds no version of PySide6 | **GRIM does not start**: "DLL load failed while importing QtCore" |
| 6.12.0 taken out first, then 6.12.1 | Loads | Loads |
| **6.11.1 over 6.12.0**, as Setup does it now outside Windows | GRIM opens with all its tabs, loses none | Not needed, 6.12.0 stays |

GRIM's own test of 3,000 rounds of delete and undo (`test_undo_delete.py`, skipped on Linux with Python 3.11 so far) aborts there with 6.12.0, "deallocating None", and passes with 6.11.1.

So the fault does not exist on Windows, and 6.12.1 would have broken every installation that is already there. The Assembly session found the Linux half of that; my first check had loaded Qt only.

**Cause.** In 6.12.0 the packages `PySide6` and `PySide6_Essentials` both hold `PySide6/__init__.py`. It tells Windows where the libraries are, and it holds the version. In 6.12.1 only `PySide6_Essentials` holds it. pip installs the new `PySide6_Essentials` first and takes out the old `PySide6` last, and the file with it. A comment in `requirements.txt` warns of it.

## Scripts

- `setup_again.py CHECKOUT` installs what `main` requires, then runs Setup again with the requirements of the checkout (on Windows `Setup_GRIM.bat` itself), and opens GRIM after each. All right on Linux, Server 2022 and Server 2025: the second Setup takes 6 to 9 seconds and brings `h5py`, which the Exodus reader of UPD-061 needs.
- `in_place.py [CHECKOUT] [OLD [NEW]]` makes the installations of the table with pip.

On Linux pip says that the leftover `pyside6-pdf` and `pyside6-webengine` want 6.12.0. GRIM uses neither.
