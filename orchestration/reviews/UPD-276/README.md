# UPD-276: the time and memory of "Full wave" show sooner, and so does a mesh that is replaced while it is read

PO Solver session, commit `9a2b27961`, one commit on `main` 27fbd6c3. Reviewed on 2026-12-31. It builds the trial [`next_update.diff`](../UPD-275/next_update.diff) of the [UPD-275](../UPD-275/README.md) review, with tests of its own, and corrects the guide in two places. The owner approved the faster estimate on 2026-12-31; the rest are confirmed faults. Codex found the first two points.

**Result: right.** No level changes, and nothing new appears in the window.

| | Before | Now |
| --- | --- | --- |
| The mesh's file is replaced while the tab reads it or tries how fast it is, and GRIM stays in front | the old body stayed on the screen until the window was activated or **Solve** pressed | the new one is read right away. The same for the mesh of a coated area |
| **Full wave** is checked | the tab tried PO in four ways first | PO is tried once it is chosen, and what was found for either method is kept |
| A material file that doesn't cover the frequencies | "The estimate needs 5 to 5 GHz." | "The run needs 5 GHz." |
| The guide on accuracy | "nearly every single look comes within 3 dB" | 96 to 99% of the single looks, with the frequencies from which on the triangles are the coarsest and what that costs |
| The guide on coatings that are hard for **Full wave** | a negative reactance | next to no loss with a negative or a large one, such as 5 + 400j ohm |

A file that is replaced after all has been read still shows only once GRIM's window is activated, an entry is changed or **Solve** is pressed. That is on purpose: otherwise the tab would have to look at the file all the time. **Solve** always takes the file that is there.

## How soon the time shows

181 looks at 1.5 GHz, four processors, vehicles triangulated as by CAD ([`first_estimate.py`](../UPD-275/first_estimate.py)). "Before" is `main`; the session's numbers are from its own machine.

| Vehicle | Before, here | Now, here | Before, session | Now, session |
| --- | --- | --- | --- | --- |
| Rocket with canards | 23.0 s | 6.0 s | 16.3 s | 3.7 s |
| Straight wings and tail | 18.5 s | 4.4 s | 12.9 s | 2.6 s |

After that PO's time shows 4.9 to 5.2 s after PO is chosen (session: 2.8 to 4.0 s), and that of **Full wave** at once when it is chosen again.

## Checked

| What | Result |
| --- | --- |
| The change, read completely | no fault found |
| [`replaced_file.py`](../UPD-275/replaced_file.py): a ball and a rocket take turns under one name while the tab reads, tries PO or tries **Full wave**, on Linux and on Windows | the new size and time show in all 10 cases on each. After all has been read they show as said above. **Solve** solved the file that was there in all 14 runs on each |
| [`odd_drives.py`](../UPD-275/odd_drives.py): a drive that takes two seconds to tell a file's date, and one that numbers its files anew at each look | the window stands still for 0.0 s; the mesh is read once, and **Solve** finishes. On both systems |
| [`toggles.py`](toggles.py): random clicks in the tab (method, boxes, frequency, mesh replaced, deleted, brought back, damaged, **Solve**, **Cancel**, tab hidden) while it reads and tries; at the end it must tell the same as a tab opened anew | right in 10 of 10 rounds on Linux and 8 of 8 on Windows, about 1,200 and 1,000 actions |
| The window with bare metal, with coatings for blocks and for a part, and in the whole of GRIM ([`UPD-274/in_window.py`](../UPD-274/in_window.py), [`UPD-275/in_window.py`](../UPD-275/in_window.py), [`part_in_window.py`](../UPD-275/part_in_window.py), [`main_window.py`](../UPD-274/main_window.py)) | times, memory, messages, files and canceling are right. The coated nose was told as 80 s and 1.4 GB and took 65 s and 1.3 GB. A run ends 0.1 to 0.2 s after **Cancel**, without a file and without a process left |
| Nine runs with PO and three with **Full wave** in `main` and in this version ([`same_files.py`](../UPD-274/same_files.py)) | the same files to the last bit |
| Random use of all tabs on Linux | one crash, by a fault that `main` has as well, see below |
| Random use of all tabs on Windows, 3,621 actions in five minutes | 0 errors |
| The complete Linux and Windows runs, 115 test files and 14 probes each | all passed. `test_mask_cut` ran out of time in the first Linux run, because I had other work on the machine; by itself it passes |

**A price:** a run of **Full wave** that starts before PO has ever been tried costs a second reading of the mesh in the background later, if PO is chosen then. The large shape is no longer kept in memory for it.

## Found on the way: a fault that `main` has as well

With **Full wave** checked, a 0 among the frequencies raises "division by zero" in the tab, and so do 1e-300 and 1e200. It happens while 0.5 is typed, or with a range that starts at 0. Mostly it is only a line on the console. But if the 0 stands there when GRIM's window is used again, or the PO Solver tab is opened again, the error arises inside a method that Qt calls. With Python 3.11 PySide6 then ends GRIM without a message, and what was not saved is lost. I saw this on Linux and on Windows. With Python 3.12 or later GRIM goes on. More on this kind of crash: [`crash_in_background`](../crash_in_background/README.md).

- **Since when:** UPD-274. `main` crashed in the same way before this update, so the update neither brought the fault nor made it worse. It is corrected in [UPD-277](../UPD-277/README.md).
- **Repeat it:** [`odd_entries.py CHECKOUT away`](odd_entries.py) types 0 and goes to another window and back. `odd_entries.py CHECKOUT` lists which entries raise an error, with each method.
- **A remedy that was tried:** [`zero_frequency.diff`](zero_frequency.diff), with a test. Six runs of quick random use around the tab, 14,381 actions under a debugger, had no crash and no error with it. Without it GRIM crashed after about 350 and 670 actions of the same kind. No time is told for such frequencies then, and **Solve** still says "Enter frequencies above 0 GHz, from low to high."
