# `main` b00f9b82 on the owner's Windows PC

**Asked for by the owner on 2026-12-28. This page is the request; the result goes on [the board](https://github.com/14cole/20261028_GRIM/issues/81) as one comment.**

Version: `b00f9b823d9a680fc7ad84f6ccced311916e034c`, all 180 updates. The PC's last check was `27f42d0b`; 56 updates came since. The full tests, the probes, random use and the window scripts of every update have run on GitHub's Windows machines, so none of that is needed. Only what a real PC adds:

1. **The update over the old test folder.** Copy the new version over the test folder of the last check, with its `.venv`, and delete nothing. `Setup_GRIM.bat` and `requirements.txt` are unchanged, so setting up again isn't needed. Then start `Launch_GRIM.bat`, `tools\FREDDY\Launch_FREDDY_GUI.bat` (this file changed) and `tools\GHOST\Launch_GHOST_GUI.bat` as with a double-click. Expected: each window opens, GRIM's seven tabs all open without a message, the console shows no error, and `GRIM_Backend\run_diagnostics.py` ends with "RESULT: READY". Python files of older versions that stay behind do no harm.
2. **The real PowerPoint**, as last time: a deck from the PPT tab with and without a template, and plots from Plotting. Among the plots:
   - an ISAR image made with "Recommended" from a sector of 60 degrees or more. New: the corners that the data can't show stay blank. They have to be blank on the slide too, in the color of the plot's ground;
   - a view of Phase Analysis with several datasets, whose legend now stands beside the plots.

   Expected: each picture on a slide is the plot GRIM shows, nothing cut off, the decks open without a repair message, and PowerPoint windows that were open before stay open. New since the last check: when pywin32's cache for PowerPoint is damaged, GRIM goes on without it.
3. **[pc_check.py](pc_check.py)**, about five minutes. Fetch this branch just before, because the script may still get a correction. Close nothing and change nothing for it; it only needs the PC to be otherwise idle.

       TEST_FOLDER\.venv\Scripts\python.exe orchestration\reviews\PC_b00f9b82\pc_check.py TEST_FOLDER

   It opens GRIM's windows by itself with files and settings of its own, doesn't use the mouse pointer or PowerPoint, and removes its temporary folder. It checks every tab in every theme, ISAR and Mask Cut, FREDDY, Assembly's tables, long runs of the PO Solver and of GHOST on all processors with Cancel and with GRIM closed in a run, and that GRIM's saved settings and files are as before. Expected last line: `ALL IN … s: … right, 0 wrong`. Then look at the sheets `results\sheet *.jpg`: is anything cut off, overlapping, unreadable or in an odd color?
4. **Excel, if it is installed:** open the CSV files in `results\tables` that the script leaves. Expected: every value in its own column, numbers as numbers, and °, ε, – and the minus sign shown right.

Not needed: files dragged with the real mouse, the light mode of Windows, and any other scale of the display.

Please leave the owner's own installation, GRIM's saved settings, open PowerPoint and Excel windows, and the settings of the display as they are, and don't change GRIM's files. If something is wrong, don't fix it: the report goes to the session that owns that part.
