# UPD-284, 285 and 286: PO Solver and Full Wave in tabs of their own

PO Solver session, `ead93e17`, `1fe80036` and `66b81949` on `claude/dazzling-clarke-601v96`, each on top of the one before, starting at `main` fd2fc961. The owner asked for it on 2027-01-02.

**State: in `main` since 2027-01-02** ([6a23cafb](https://github.com/14cole/20261028_GRIM/commit/6a23cafbd41c46b788cb6f57a8884463eada69ca)). The three were checked together.

## What they do

1. **Full Wave is a tab of its own,** right behind PO Solver and before Assembly. Both tabs have the same layout. Only PO Solver has the **Method** list (**PO** and **PO with GHOST's round body**), **Advanced**, **Show bounces** and the rows for flipping normals.
2. **Each tab has its own entries, runs and plot.** A run can go on in each at the same time. Both tabs open the results of both.
3. **One button in each tab takes over the setup of the other:** **Mimic PO tab setup** in Full Wave, **Mimic Full Wave tab setup** in PO Solver. One click enters the mesh, the units, the materials with their colors, the radar looks, and a folder that was chosen for results. There is no window and no question. The method, the bounces, flipped normals, a name that was typed and the runs stay as they are. Without a mesh in the other tab the button is gray, and its tooltip says so.
4. **The guide of full wave has a page of its own,** [`FULL_WAVE.md`](https://github.com/14cole/20261028_GRIM/blob/main/GRIM_Backend/docs/FULL_WAVE.md).

No result changes. After the update PO Solver begins with the last entries, by PO if they were for full wave, and Full Wave begins empty.

![The Full Wave tab on Windows, with the setup that one click on Mimic PO tab setup took from the PO Solver tab](full_wave_tab.png)

![The PO Solver tab on Windows, with the same mesh, materials and looks](po_solver_tab.png)

## Checked

- **The same layout.** With the same mesh both tabs have the same four groups, as wide and in the same order; in PO Solver they stand one row lower because of the **Method** list. GRIM's example rocket was entered, solved and looked at in both.
- **In the running window** ([`in_window.py`](in_window.py)), every step with the tabs as a person would use them:
  - Only the tab that is shown reads a mesh and tries the solver. A tab that is left while it tries is still within a second, and tells the time once it is opened again. A mesh that was saved anew behind another tab is read when its tab is opened.
  - A run in each tab at the same time: both results are the same to the last bit as alone. Together they take longer, as they share the computer: 7.3 instead of 5.9 s and 35.4 instead of 27.0 s here.
  - The button, in both directions: with blocks and their colors, with a coating on a part of the skin, with even and uneven looks, with text that was typed without leaving the field, and with entries that make no sense, which **Solve** then refuses in words. While either tab solves; its run ends as it was started. With a tab that was not opened yet, and with its mesh gone since.
  - A file that a run in one tab will write is refused as a name in the other, and the proposed name steps over it.
  - **Use these settings** on a run of the other tab, **Open result…** with results of all three methods in either tab, **Show in Plotting** and **Use as the body in Assembly** from both.
  - Meshes that full wave can't solve (a hole, two solids that touch, too high a frequency): the line under the units and **Solve** say why, and nothing runs.
  - GRIM closed while one tab or both solve: it names them, stops them within 0.3 s, leaves no file, and then closes. Started again, each tab has its own entries.
- **Entries that earlier versions kept** ([`earlier_version.py`](earlier_version.py)): made by `main` fd2fc961 and by the version that was last checked on the owner's PC, cc7573ce. With Full Wave opened first its button takes the setup all the same, and PO Solver begins with it. The earlier versions also understand what this one keeps.
- **Back and forth at random** ([`switching.py`](switching.py)): four runs with 919 actions in all, 220 of them changes between the two tabs and 52 setups taken over by the buttons, with meshes saved anew, deleted and brought back, runs begun and canceled. Nothing is tried behind another tab or beside a run, and in the end each tab tells the same as a new one with its entries.
- **On a real Windows screen** ([`picture_on_windows.py`](picture_on_windows.py)), Server 2025, with the real mouse: the two pictures above.
- **The same results** ([`same_runs.py`](same_runs.py)): the example rocket, bare and with coated fins, by PO, by PO with GHOST's round body and by full wave gives the same files as `main` fd2fc961, to the last bit in all 24 arrays. 600 random entries give the same order to the solver, the same name and the same looks, or are refused as before.
- **Themes and narrow windows** ([`pictures.py`](pictures.py)): both tabs in all four themes, in a wide and in a narrow window. No button and no word is cut off.
- **All tests** on Linux with Python 3.11 (129 files), and those about the two tabs and Assembly with Python 3.13, too. Of the 2,308 results that the tests record none has changed against `main`; only the names and the order of the tabs have.
- **On Windows** (Server 2022, Python 3.11): all 115 test files and all 14 probes pass; 7,987 random actions in the whole window without an error; the clicks back and forth; the script for the owner's PC ([`on_pc.py`](../UPD-275/on_pc.py)), whose full-wave levels are within 0.005 dB of the ones in the reviews. The window script above passes on Server 2022 and on Server 2025.
- **Random use on Linux:** 1,475 actions in the whole window and 1,132 on the Full Wave tab, where 30 runs were done, without an error.
- **How a program ends on Windows after a run that was canceled** ([`ends_after_cancel.py`](ends_after_cancel.py)): closed the way GRIM closes, all of 200 programs with the two tabs ended without an error, and all of 200 with `main`. Programs that stop at once with the window still open, as some scripts here did, crash now and then, 5 of 200 with the two tabs and 4 of 200 with `main`.

Left as it is: [`ASSEMBLY_WORKFLOW.md`](https://github.com/14cole/20261028_GRIM/blob/main/GRIM_Backend/docs/ASSEMBLY_WORKFLOW.md) says of a body from either tab that it is marked as an estimate. Assembly calls one from Full Wave "Body (full wave)", as before.
