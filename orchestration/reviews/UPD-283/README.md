# UPD-283: one Method list in the PO Solver tab

PO Solver session, `34b80492` on `claude/dazzling-clarke-601v96`, starting at `main` 67fe59ba. The owner approved it on 2027-01-02.

**State: in review.**

## What it does

1. **One list, "Method",** takes the place of the two check boxes **Solve the round body with GHOST** and **Full wave**. Its entries are **PO**, **PO with GHOST's round body** and **Full wave**. A run always had exactly one of these three; the list now shows it that way.
2. **What the mesh doesn't allow is gray,** and its tooltip says why. If another mesh takes the chosen method away, PO takes its place, and the line under the units says so until the next choice.
3. **A fault of `main` is corrected on the way:** **Use** on a run entered PO without a word if a mesh was open that doesn't allow the run's method. With a rocket that has a hole, and with a slab, `main` loses the method in 3 of 6 cases; now all 6 are right.

No result changes, and files and runs of earlier versions open as before.

![The PO Solver tab with the Method list open, on Windows](method_list.png)

## Checked

- **The same results.** GRIM's example rocket, bare and with coated fins, solved through the tab by each of the three methods in `main` and in this version: all six files are the same to the last bit, and so are their names and the words of the run list ([`same_runs.py`](same_runs.py)).
- **The same entries.** 300 random entries in both versions are being compared.
- **In the running window** ([`in_window.py`](in_window.py)): the list by mouse, arrow keys, Home, End, Page Up, Page Down and first letters; the wheel leaves it alone; gray entries can't be chosen by any of them. A mesh that takes the method away, other units and frequencies after it, the first mesh again. **Use** on runs by all three methods with the rocket that has a hole and with the slab open. GRIM started again, also with the mesh gone or with a hole in it since. The mesh saved anew while it is open. Another method while a run goes on: three runs in a row are solved by the method that was chosen at each **Solve**.
- **Entries and results of an earlier version:** being tried in both directions ([`earlier_version.py`](earlier_version.py)).
- **On a real Windows screen** ([`on_windows.py`](on_windows.py), [`picture_on_windows.py`](picture_on_windows.py)), Server 2022 and 2025, in all four themes: the open list looks like the one for the units.
- **A change of method** takes 2 to 50 ms, also with a mesh of 64,704 triangles, no longer than in `main` ([`change_time.py`](change_time.py)).
- **Would its tests notice a fault?** Broken versions of the list are being tried ([`mutants.py`](mutants.py)).
- **Earlier window checks** of the tab, one after the other, are running.
- **Complete tests** on `main` plus this update: 129 of 129 files on Linux, and `test_po_solver.py` on Python 3.13. On Windows all 115 test files, the 14 window checks and 4,601 random actions, no error ([run](https://github.com/14cole/20261028_GRIM/actions/runs/53248594361)).
- **Random use** of the running window on Linux: comes last.

Left as it is: one sentence of the guide, "Else leave it at **PO**.", where "Otherwise" would read better.
