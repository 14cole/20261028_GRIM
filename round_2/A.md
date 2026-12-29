REVIEW  
Area: PPT, round 2, part A  
For: PPT tab session, session_01YC27C1qqFzfQfMrMZYAsyS  
Commit reviewed: 86a884201a89e25cbbef3b55376a9099884b41f6  
Computer: Debian 13 x86-64, Python 3.12.14, PySide6 6.11.1 offscreen, Matplotlib 3.11.2 with font fallback. **No Windows PowerPoint. All Office automation simulated.**  

Findings: P23–P29. [Reproduction scripts](https://github.com/14cole/20261028_GRIM/tree/review/ppt-codex/round_2). All data synthetic. File references are under GRIM_Backend, mostly reports. I used a sparse checkout, with the earlier scripts only in A1.

### Close probes

In a disposable parent directory use `venv/bin/python round_2/close/closing.py CASE` in a fresh process for each case. Set TREE to the sparse checkout if it isn't named grim. On Unix run **hang** under an external timeout, e.g. `timeout 30s venv/bin/python round_2/close/closing.py hang`. A timeout can leave the private test folder behind. All PowerPoint calls here are simulated at the exporter boundary. The actual window, close event, prompt, Qt thread and dirty tracking run.

**P23. An unresponsive exporter traps the main window inside Close.**  
Harm — The user cannot get back to other work to save it. Termination could lose it. No real loss or Windows shutdown observed.  
Steps — `hang`. Add a VV azimuth section, choose a fresh output, close GRIM, choose Export deck. Simulated writer waits forever.  
Came out / should come out — At 1.7 s, 16 timer callbacks plus the prompt, visible window and wait cursor, active worker. Close never returned before external timeout. A stalled export should leave a way back to other tabs while retaining the running thread.  
File and line — reports/deck.py 146–166 excludes user input without a deadline. ui/app.py 2473–2485 checks recorder and derived data afterward.  
New since a3a89518 — Yes for this close path. The older window closed immediately without prompting.  
Refutation — Repeated. `delay` releases the same worker from a timer and Close then succeeds. `failure` keeps the window open and dirty.  
How sure — High for a blocked writer, unknown frequency with Office.

**P24. The sole exported deck can be replaced from GRIM and still count as saved.**  
Harm — Only current plots survive closing. Replacement was authorized, so this is a gap in the close safeguard, not an unauthorized overwrite.  
Steps — `replace`. Add one section titled FROZEN, export deck, change report title to CURRENT, build preview, export current plots only to the same file and accept Replace, close.  
Came out / should come out — File changed from FROZEN to CURRENT, deck marked clean, GRIM exited. Expected a deck-specific warning before discarding the last in-memory copy or at replacement.  
File and line — reports/workspace.py 3226, 3247–3253, reports/deck.py 104–117. Only deck keys remembered.  
New since a3a89518 — Same loss on older version, which had no prompt.  
Refutation — Repeated in fresh processes with real file readback of simulated titles. `different` preserved FROZEN in a separate destination.  
How sure — High on behavior, medium on whether this merits a change given the generic Replace confirmation.

Checked — `ok`, `cancel`, `delay`, `failure`, `warning`, `script`, `dataset`, `changed`, `png`. Exporter warning kept GRIM open but clean. Cancel at either subsequent dirty recorder or dataset prompt kept GRIM open. Renaming and replacing the source marked the row and left the already saved snapshot clean. Real PNG export let GRIM close, which protects pictures but does not preserve an editable deck. No actual Windows logoff or PowerPoint, native file pickers or live solver shutdown.

### Imprinter A5 (simulated PowerPoint, actual Qt button handlers)

**P25. A failed shape type read sends the first profile to the wrong picture.**

- Harm — wrong location, size and crop on a real picture. The warning calls the unreadable picture a non-picture.
- Steps — `python round_2/office/imprint2.py grim`, pair type. Capture two pictures at left 10 and 70 pt. Select two at 40 and 40. Click Imprint while the first target's Type read fails once.
- Came out / should come out — 40,10 and “Skipped 1 non-picture shape(s).” Both are pictures. The tooltip's equal-count contract gives 10,70. If identification fails, leave 40,40 and say so.
- File and line — image_imprinter.py 303–335, 347–348, 553–559.
- New since a3a89518 or older — older, reproduced there.
- How I tried to refute it — two fresh runs, identical inputs without that read failure pair correctly. Both targets are the same class and Type 13.
- How sure — high on error handling, unknown rate of live COM refusal.

**P26. An aspect lock write failure can leave a wrong frame or lock with a success message.**

- Harm — distorted placement or unexpected stretching on the next resize. Even a rollback can claim complete success with the lock changed.
- Steps — same script, single unlock/relock. Capture a 100×200 pt frame. Uncheck Crop. Select one locked 300×200 picture. Click Imprint with a one-shot refusal to unlock, then repeat with a refusal to re-lock.
- Came out / should come out — both say “Imprinted 1”. First gives 300×200 because the final 200 height forces width 200×1.5. Second gives 100×200 unlocked. Expected 100×200 locked or an error. In a two-target batch with a second refusal on CropBottom, “All pictures are as they were” despite first lock now off.
- File and line — image_imprinter.py 172–187, 201–237, 370–375.
- New since a3a89518 or older — both single failures older, the explicit false rollback assurance is new.
- How I tried to refute it — repeated in fresh processes, removed crop from the one-target case. With no refusal, correct frame and lock. The re-lock case does not depend on resize arithmetic.
- How sure — high on suppressed error, medium on live effects.

Checked and right — [Microsoft Learn, CropLeft, Remarks](https://learn.microsoft.com/en-us/office/vba/api/powerpoint.pictureformat.cropleft). A 100 pt original doubled with 50 pt crop removes 100 displayed points. Three two-picture nested-group batches at 0.75×, 3× and 4×, including linked Type 11, angles 0°, 35° and 90°, copied the raw margins and frame. Each restored ten fields when target two rejected CropBottom. Adding 0.1 pt broke equality. A raw 50 pt crop hides 50%, 25% or 12.5% of a 100, 200 or 400 pt original. Equal fractions are not promised.

Not checked — actual rotation transforms, grouped coordinate changes, link refresh, selection order and COM failure rates. Rotation and link type were preserved fields in the simulation.

### P27. The left-out frequency notice names the very cut that survived.

**Harm** — The number in the plot is correct. A user deciding whether to trust a comparison is told the opposite of what happened.  
**Steps** — `warnings_probe.py`. Select both 10,000,000,000 and 10,000,000,400 Hz on A, then also check B which has only 10,000,000,000.  
**Came out / should come out** — The list distinguishes 10 and 10.0000004 GHz. After adding B the checked value is 10 GHz. The notice says “left out: 10 GHz.” The set difference is 10.0000004 GHz.  
**File and line** — workspace.py 1893–1899 and 3471–3476 round the missing value independently to eight significant figures.  
**New since a3a89518 or older** — This misleading notice is new. The old version omitted the notice altogether.  
**How I tried to refute it** — Repeated the two-cut case in Hz and MHz, at 50 and 400 Hz separation. Removed B and read back both exact values. A 2 kHz separation gives the correct notice. The variant CSV's 10000.000399999999 MHz is normal floating-point roundoff.  
**How sure** — High.

### P28. A valid dataset name can block preview and image export.

**Harm** — Beyond the known dollar-sign substitution, one label can prevent the whole slide being made.  
**Steps** — Rename to `cost $A__B$`, select PPT, Preview with a shared legend. Try inside legends too. See `warnings_probe.py` and `labels.py`.  
**Came out / should come out** — Preview returns false. Both PNG renderers raise a math parsing error on the second underscore. The same text renders with literal parsing. Even a single dollar preceded by a backslash changes the pixels from literal text.  
**File and line** — report.py 824–840, 1035–1044, 1118–1129.  
**New since a3a89518 or older** — Older.  
**How I tried to refute it** — Fresh processes, both renderers. `run A__B`, a leading underscore and an unpaired ordinary dollar rendered. A one-letter change changed the control image.  
**How sure** — High. No claim about PowerPoint text boxes.

### P29. The uneven-step warning can miss repeated fine sampling around glints.

**Harm** — A sample percentage can be mistaken for angular coverage. This is a heuristic miss, not a request to reweight the data.  
**Steps** — `sweeps.md` records prior calls. Run `sweeps.py` and `warnings_probe.py`. For every 30° interval sample [0,2) at 0.1°, [2,30) at 1°, powers 100 and 1. Choose Exceedance.  
**Came out / should come out** — No uneven warning. The 20 dBsm step correctly reads 240/576 = 41.67%. The bright arcs cover 24/360 = 6.67%. I expected a warning. As a second measure 10 log₁₀ of the mean is 16.258 dBsm per look vs 8.808 by angular extent.  
**File and line** — statistics.py 104–161 uses the single most crowded contiguous arc.  
**New since a3a89518 or older** — The warning is new, the earlier build was also silent.  
**How I tried to refute it** — Repeated in degrees and radians. A uniform 1° sweep gives 6.67%. The same fine patches trigger the warning in 90° sectors. A tenfold 40° patch warns both before and after rotation across north.  
**How sure** — High on behavior, medium on changing the threshold. A separate measure across disjoint patches seems worth testing.

### Checked and right

- A1 — `replay.py` runs the earlier scripts on scratch copies. Also use `--variant seam edges gaps freq refused transfer office imprint hertz matching selections late checks pictures reference companions`. Variant uses dimensionless dB, with different peak spacing, frequency offsets, slide sizes, crop side and locked dimension. The equality probes reject changed values. I repeated matching with a longer load wait because one second read the selection too early.
- P1/P3–5/P15/P20 — Repeated seam max 40 or 30 dB, P50 10 dB, missing opening filled even with the companion. Full cuts accepted, holes and broadened sectors refused. Singleton peaks visible at 120/160 dpi with offset controls. Refused redraw blocked capture. K4 retained request-time names through the rename.
- P7/P8/P10/P12/P13/P21/P22/K1 — Distinct panel and manifest titles, exact recipe restoration, hidden cut returns, no reused row or ordering loss in the checked cases. P27 qualifies P8. The old three-match predictions fail as expected. Five directions match across signed and unsigned conventions and the 0.0000015° near neighbor now matches before and after Wrap.
- P6/P11/P14/P16–18/K5 — Simulated Office with real disk. A newly arriving file survives both timings. Existing files need approval. Unreadable crop and second-target location failures protected the original values. Generic preflight succeeds. Template check and export agree at widths 960, 958, 720, 961, 957 and 800 pt for 540 pt height. Two denied cleanups named the staging files. The 500 W and 250 M titles still exceed the box (2.25× and 1.13×), consistent with P19's warning-only status.

**A4.** No stale copy reproduced. In `round_2/plots/background.py` I requested a copy immediately after changing tabs, on completion and after another event pass for 401 azimuths × 301 frequencies, using actual Qt workers. Early requests added nothing (including a second Waterfall with reversed data and Composite replacing ISAR). All ten subsequent copies matched source row names, grid references and mode titles. The two captures of each plot were byte-identical. The Waterfall's 0/6.0206 dB and reversed 26.0206/20 dB matched 20 log₁₀ of the field and the bright halves swapped. Zero phase placed the range ridge at zero and both coherent and composite peaks at the center, in the arrays and the 2366 × 1168 PNGs. Wrong-row, +0.1 dB and displaced target checks rejected. ISAR retained the name in the source record, with no name in its single-panel title. I did not check absolute ISAR calibration, all worker interleavings or actual PowerPoint placement.

**Not checked** — Real Windows shutdown, desktop scaling and COM, an exhaustive scheduler, and all possible legend syntaxes. The two 60° gaps were silent, but a missing arc and an intentional partial cut can look identical. A 10° double-density patch did warn (about 6% vs 3%), more sensitive than my ten-point screening rule. Open/closed, signed, float32, jitter, partial, one missing and periodic losses stayed quiet. Same-basename overlays remain ambiguous as in round 1. P2/P9, P19 and K3 remain owner decisions.
