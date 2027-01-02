# UPD-283: one Method list in the PO Solver tab

PO Solver session, `34b80492` on `claude/dazzling-clarke-601v96`, starting at `main` 67fe59ba. The owner approved it on 2027-01-02.

**State: in `main` since 2027-01-02** (`fd2fc961`).

## What it does

1. **One list, "Method",** takes the place of the two check boxes **Solve the round body with GHOST** and **Full wave**. Its entries are **PO**, **PO with GHOST's round body** and **Full wave**. A run always had exactly one of these three; the list now shows it that way.
2. **What the mesh doesn't allow is gray,** and its tooltip says why. If another mesh takes the chosen method away, PO takes its place, and the line under the units says so until the next choice.
3. **A fault of `main` is corrected on the way:** **Use these settings** on a run entered PO without a word if a mesh was open that doesn't allow the run's method. With a rocket that has a hole, and with a slab, `main` loses the method in 3 of 6 cases; now all 6 are right.

No result changes, and files and runs of earlier versions open as before.

![The PO Solver tab with the Method list open, on Windows](method_list.png)

## Checked

- **The same results.** GRIM's example rocket, bare and with coated fins, solved through the tab by each of the three methods in `main` and in this version: all six files are the same to the last bit, and so are their names and the words of the run list ([`same_runs.py`](same_runs.py)).
- **The same entries.** 300 random entries of method, mesh, units, looks, bounces, normals and coatings in both versions: the tab hands the same to the solver, or refuses with the same words, and proposes the same file name.
- **In the running window** ([`in_window.py`](in_window.py)): the list by mouse, arrow keys, Home, End, Page Up, Page Down and first letters; the wheel leaves it alone; gray entries can't be chosen by any of them. A mesh that takes the method away, other units and frequencies after it, the first mesh again. **Use these settings** on runs by all three methods with the rocket that has a hole and with the slab open. GRIM started again, also with the mesh gone or with a hole in it since. The mesh saved anew while it is open. Another method while a run goes on: three runs in a row are solved by the method that was chosen at each **Solve**. **Use these settings** on a run by PO of the mesh that took the method away ends the line about it.
- **Entries and results of the version before** bring their method back, and `main` also understands those of this version ([`earlier_version.py`](earlier_version.py)).
- **On a real Windows screen** ([`on_windows.py`](on_windows.py), [`picture_on_windows.py`](picture_on_windows.py)), Server 2022 and 2025, in all four themes: the open list looks like the one for the units.
- **A change of method** takes 2 to 50 ms, also with a mesh of 64,704 triangles, no longer than in `main` ([`change_time.py`](change_time.py)).
- **Would its tests notice a fault?** Of 21 versions with one fault each, its tests notice 20 ([`mutants.py`](mutants.py)). The one left, **Use these settings** not ending the line about a lost method, is tested in the running window above.
- **Earlier window checks** of the tab, made for UPD-274 to 278, pass with the list as they did with the check boxes: entries that make no sense, coatings by block and on a part, a mesh that is replaced while it is open, runs that are canceled, the tab closed while it still tries the solver, and random changes of everything at once.
- **Complete tests** on `main` plus this update: 129 of 129 files on Linux, and `test_po_solver.py` on Python 3.13. On Windows all 115 test files, the 14 window checks and 4,601 random actions, no error ([run](https://github.com/14cole/20261028_GRIM/actions/runs/53248594361)).
- **Random use** of the running window on Linux: 2,871 actions, no error.

Left as it is: one sentence of the guide, "Else leave it at **PO**.", where "Otherwise" would read better.
