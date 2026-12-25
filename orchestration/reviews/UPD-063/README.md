# UPD-063 and UPD-065: a tab of its own for the PO solver, between GHOST and Assembly

The Assembly session moved "Estimate from mesh" into its own tab, PO Solver, as the owner asked. UPD-065 added list and range entries, one line per material, and inches by default. Reviewed up to commit `963b0d22`.

**State: right.** The first version (`d2f17503`) had eight faults. All are corrected, and I repeated each one on the final version:

| | What happened | Now |
|---|---|---|
| 1 | The 3-D view drew hidden parts over the front ones, so a closed box looked open | Another block than the one in front on 0.1 to 2.4 % of the body's pixels, at edges |
| 2 | An existing file was replaced without a question when the save window was canceled or the name had no `.grim` | GRIM asks first |
| 3 | Solve pressed while the mesh was still read showed nothing, could not be canceled, and could end GRIM with an abort | It counts as a run: entries locked, Cancel shown, closing GRIM works |
| 4 | A finished run was lost when its folder could not be written | Noticed before the solve |
| 5 | "Open result…" showed files made in Plotting 11 dB too high | The levels are those of the file |
| 6 | Materials disappeared when the mesh was exported again with one block only | The tab asks to check the materials |
| 7 | The same skin in two blocks: their order decided the material | Refused, and it says why |
| 8 | Empty or damaged files ended in an error that nobody saw | 400 damaged files, all explained |

## How it was checked

`tab_use.py` and `tab_faults.py` use the tab as it is since UPD-073, with the list of runs. For an older version take them from the history.

| Script | What it checks | Result |
|---|---|---|
| `tab_faults.py CHECKOUT` | The eight faults | All right |
| `tab_use.py CHECKOUT [says,looks,area,open,time]` | What the tab says about steps and time, ranges, new exports, Open result… and solving again | All right. The told time is 0.7 to 1.3 times the real one |
| `tab_window.py` | The tab in the whole window at six sizes and in seven states, closing GRIM during a run | All right. The window stands still for 0.3 s at most while a mesh of 131,072 triangles is read. For the tab with the list of runs it was written anew, see `../UPD-073/tab_window.py` |
| `shape_view.py CHECKOUT` | The 3-D view against my own drawing of six bodies | All right |
| `on_windows.py`, `on_windows_150.py` | The same with real windows on 1920 x 1080, at 100 and 150 percent | All right |
| `windows_tests.diff` | Two tests that failed on Windows for reasons of the tests | Taken over |

An independent review tried blocks in another order, thin fins with a material on each side, frequency and angle sweeps, bodies in inches, coated and with flipped normals, three vehicles saved before this update, and 870 random actions. It found points 2 to 8.
