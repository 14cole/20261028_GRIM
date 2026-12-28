# `main` b00f9b82 on the owner's Windows PC

**Right, except for some of FREDDY's reports in Excel.** [UPD-181](../UPD-181/README.md) has corrected them since, and FREDDY's small flaws too. Asked for by the owner on 2026-12-28; the PC's report is [on the board](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8156130047), and what was asked stands [below](#what-was-asked).

| On the PC | Result |
| --- | --- |
| The new version copied over the old folder, the three starters, all seven tabs | Right |
| The real PowerPoint: two decks of 15 slides, ISAR with blank corners, Phase Analysis with legends beside the plots, other presentations open | Right, 171 of 171 checks |
| [pc_check.py](pc_check.py) | 92 right, 0 wrong in 176 s. The example rocket takes 3.9 s with 15 processes and 12.5 s with threads alone, with the same result |
| Excel | Six of seven tables right. FREDDY's tolerance report is wrong |

I repeated what it found, and looked for more of the same. All of it is older than the newest updates: 27f42d0b has the same code for points 1 and 2.

## 1. FREDDY's reports in Excel

[freddy_tables.py](freddy_tables.py) exports every CSV of FREDDY from the real window and looks at it the way Excel does:

| File | In Excel |
| --- | --- |
| Tolerance report, `…_uncertainty.csv` | **Wrong:** `Â±5%, Îµ Â±5%`. Its two notes hold commas, so Excel spreads them over several columns |
| **Export comparison CSV** of Impedance and Off Angle | **Wrong:** `Off Angle Â· 2â€“18 GHz`, `Constant Îµr=4-0.4j` in the columns `run_context` and `stack_at_run` |
| **Thickness**, curves of the envelopes | **Wrong:** `Layer 1 Â· Constant Îµr=4-0.4j` in the column `case` |
| IBC CSV and angle CSV | Right, they hold plain letters only |

The numbers are right in all of them. **Cause:** `_atomic_text_file` and `_stage_text_file` in `tools/FREDDY/ibc/io.py` write UTF-8 without the mark at its start, and then Excel takes the file for Windows' own letters. The tables of Assembly and Plotting are written with `utf-8-sig`, and GRIM's dataset exports hold plain letters only.

**Tried** in [freddy_trial.diff](freddy_trial.diff): the mark for these three reports, and semicolons in the two notes. All eight files are then right. The IBC CSV and the angle CSV stay the same, byte for byte, and GHOST still refuses the tolerance report. FREDDY's 119 tests pass; one of them reads the report and has to skip the mark.

When a CSV of FREDDY is opened with a double-click, Excel may first ask whether to "convert large numbers into scientific notation". That comes from numbers with 17 digits. The IBC CSV needs them for GHOST. The tolerance report could do with 12, as the angle CSV has.

## 2. FREDDY's picture of the layers

The label of a sheet lies on its dashed line, as the PC reported. With a sheet on top, two sheets in a row, or a sheet below a thin layer it is worse: labels cover each other, and on the Windows Classic theme some are white on gray. From left to right: Dark, now and with the trial; Windows Classic, now and with the trial.

![A stack with five sheets in FREDDY's picture of the layers, now and with the trial](layer_labels.png)

**Cause:** in `LayerPreview` (`ibc/ui.py`) a sheet has a row of 6 dots, and its label needs about 14. In the trial the row is as high as the label, the line stops on both sides of it, and it has the color of the page's text. In a stack of sheets alone, the sheets share the whole height.

[layer_labels.py](layer_labels.py) draws three stacks in all four themes.

## 3. Small points

- **FREDDY, Inverse Design:** in a window 1366 wide the line about the selected candidate is cut off without dots. FREDDY's own `ElidedLabel` does it right (in the trial).
- **FREDDY on Windows:** a thin white line stands after "Ready" in the status bar and looks like a text cursor. Windows draws it around every item there; `QStatusBar::item {{ border: none; }}` takes it away (in the trial).
- **Plotting, Dark theme:** the arrow of **Sector Stats** touches the last letter, as in 27f42d0b. For the next update of Plotting: `QToolButton[popupMode="1"]` in `ui/theme.py` needs room for the arrow on its right.
- **GHOST on Windows:** after Cancel, the console may show "OSError: handle is closed" from Python's own `multiprocessing/queues.py`. It does no harm; the run ends and the next one works.

The trial also ran in the real window on GitHub's Windows 10 and 11, with [on_windows.py](on_windows.py): 55 of 55 checks right on each. The pictures from there showed that the last of several sheets alone lost its label; that is corrected, and so far drawn on Linux only.

Not checked on the PC: files dragged with the real mouse out of an Explorer window onto the Assembly tab.

## What was asked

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
