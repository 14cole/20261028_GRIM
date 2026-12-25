# UPD-063 and UPD-065: a tab of its own for the PO solver, between GHOST and Assembly

State: changes requested. The tab solves what was entered, fits every window, and passes all tests on Linux and Windows. An independent review and checks of my own found cases in which a file, a finished run or the right result gets lost. I repeated each one on `d2f17503` (UPD-065), the version with list and range entries and a line for each material. Those new entries are right.

All scripts take the checkout as their first argument. They work with `d2f17503` and later.

## What has to change before the merge

| | What happens | Seen with | Idea |
|---|---|---|---|
| 1 | **The 3-D view draws hidden parts over the front ones.** A closed box looks open, and a coating on the bottom shows on top. Clicks and solved levels are right | `shape_view.py`: another block or skin than the one in front on 8 to 60 % of the body's pixels, up to 96 % in one view | **Tried in `tried_view.diff`: 0.1 to 2.7 %, and all six bodies are right.** Only the triangles of one surface are sorted by depth, so all parts go into one, with a color for each triangle. Long triangles are split. A coated area is drawn as the body's own coated triangles |
| 2 | **An existing file is replaced without a question** when the save window was canceled, or when the name was typed without `.grim` or with a dot, such as `run_3.5GHz` | `tab_faults.py … replace` | Skip the question only for the very file that the save window returned, with its ending |
| 3 | **Solve pressed while the mesh is still read** shows nothing and can't be canceled. It starts later, with the entries of that moment: pressed with 3 GHz, solved with 1. If GRIM is closed meanwhile and its question about unsaved datasets stands for a few seconds, GRIM ends with an abort (`QThread: Destroyed while thread is still running`) | `tab_faults.py … early`, with 196,608 triangles | Treat the wait as a part of the run: entries locked, Cancel shown, `job_is_running` true |
| 4 | **A finished run is lost at its very end.** A folder that can't be written is noticed at 96 %, and when the last step fails, for example because another program holds the old file, the finished file is deleted | `tab_faults.py … end` | Make the temporary file before solving. If only the replacing fails, keep the finished file and tell its name |
| 5 | **Open result… shows files that Plotting made from a result 10.99 dB too high**: offset, coherent sum, regridded, other phase center. A file with VV alone raises an error, and the tab says nothing | `tab_faults.py … levels` | Take the levels from `RcsGrid.load(path).rcs_power`, and the channels that are there |
| 6 | **Materials disappear when the mesh is exported again with one block only.** A body with a coated nose is solved in bare metal, or coated all over if an earlier mesh had a coating, and nothing is said | `tab_faults.py … blocks` | The check for changed blocks also when only one is left |
| 7 | **The same skin in two blocks with nodes of their own**: the order of the blocks decides the material. From above 23.0 dBsm or -5.0 dBsm, for the same body. With shared nodes it is refused, and says why | `tab_faults.py … twice` | The same refusal after the corners were joined: `welded` and `same_corners` are there already |
| 8 | **An empty or damaged file** ends in an error that nobody sees (`EOFError`, `zlib.error`, `NotImplementedError`) | `tab_faults.py … small`, 41 of 400 files | In `tried_view.diff` |

Smaller:

- Handing a result whose mesh is gone to the Assembly tab keeps the mesh of the body before it (`tab_faults.py … small`).
- `PO_SOLVER.md` says that the tab tells up to which frequency the mesh is fine enough. It does so only after a run.

## What is right

| Script | What it checks | Result |
|---|---|---|
| `tab_window.py CHECKOUT [FOLDER]` | The tab in the whole window at six sizes and in seven states, how long the window stands still, closing GRIM during a run. Start it with `../UPD-024_to_028/run.sh CHECKOUT ../UPD-063/tab_window.py` | All right. The window stands still for at most 0.25 s while a mesh of 131,072 triangles is read, and for 0.8 to 1.2 s when another tab is opened for the first time during a run |
| `tab_use.py CHECKOUT [says,looks,area,open,time]` | What the tab says about steps and time, ranges and the button for the step, new exports, Open result… and solving again, the told time | Right, but for the empty file. The told time is 0.7 to 1.3 times the real one |
| `on_windows.py`, `on_windows_150.py` | The same with real windows on 1920 x 1080, at 100 and 150 percent, and the tests of the tab and of Assembly | Right, but for the points above (`db054051`) |

With `tried_view.diff` the tests of the tab and of the mesh pass; five places in two test files follow the new names of the groups in the view.

What the independent review also tried without finding a fault: blocks in another order, thin fins with a material on each side, plots of direct results, frequency and angle sweeps, handing over a body in inches, with blocks, coated and with flipped normals, three vehicles saved before this update, closing the tab while it reads, and 870 random actions.

On Windows, two runs of random actions ended with `KeyError: 'response'` in `use_solved_body`. That was a fault of my script: it chose the hidden Result tab, which nobody can reach with mouse or keys.
