# Files and windows: the findings, repeated

About 700 random steps in the Assembly tab (parts, folders, saving, opening, building, other windows), 106 random runs in the PO Solver tab, canceled builds, and files that another program holds. The PO Solver tab was right in all of them. In the Assembly tab:

**1. After "Save as" the form keeps reading the first vehicle's files. Confirmed.**
"Save as" copies the points and lines beside the new vehicle, but the parts in the window still name the first one's files. Delete the first vehicle, and the new one misses its files. If another window changes the first vehicle, the change gets into the new one: 21 % of the samples within 40 dB of the peak more than 3 dB off, up to 28.5 dB. A build under another name does the same.

**2. "Find files…" can give a part the file of another part. Confirmed.**
If one missing file is found and another of the same content or name belongs to a part that is there, the search takes that one: 74 % of the samples more than 3 dB off, up to 30.8 dB. No message.

**3. A part left out with Use comes back when its points are dropped again with other names and places. Confirmed.**
15 % of the samples more than 3 dB off, up to 21.8 dB. The same after changing the units and back.

**4. "Single points and lines" shows a vehicle that was never built. Confirmed.**
After **Build** and **No** in the question about replacing a file, the page shows the parts of the build that didn't run.

**5. Two compared files of the same name have the same label. Confirmed, small.**

All five went to the Assembly session.

Scripts: `files_save_as.py`, `files_build_elsewhere.py`, `files_other_window.py` (1), `files_find_other_part.py` (2), `files_left_out_back.py`, `files_left_out_more.py` (3), `files_single_points.py` (4), `files_same_names.py` (5); `files_random_vehicles.py`, `files_random_left_out.py`, `files_during.py`, `files_moved.py`, `files_cancel_close.py`.
