# UPD-225 to 230: Assembly's line on Results and eight fixes, four updates for ISAR, Range Cal and Plotting

In `main` since 2026-12-29 (`bd952868`). Tested together: 120 of 120 test files on Linux (1,565 tests, 24 of them new) and 106 of 106 on Windows.
Of 2,308 recorded results 2,305 are the same to the last digit. The three others are images of a sweep with uneven frequencies, which UPD-230 is meant to change.
On Windows my own ISAR probe failed, because it compared with a sum that gives every sample the same weight. It is corrected and is repeated with the next Windows run.
Random use: 3,410 actions on Windows and 2,174 on Linux without an error.

| Update | What I measured | What stays |
|---|---|---|
| **UPD-225**, Assembly: Results says when the vehicle has changed since the build | The line appears for each kind of change (parts, settings, files on disk, looks), goes away when the change is taken back, and does not stand there otherwise. Readable on Dark and on Windows Classic ([`changed_since.py`](../four_additions/changed_since.py), [`results_line.py`](../four_additions/results_line.py)) | A file that was saved again with the same contents counts as changed |
| **UPD-226**, ISAR and Az. vs D.R.: sweeps with rounded angles or frequencies | 0 of 76 frequency steps and 0 of 68 azimuth steps are left uncorrected, before 13 and 8. Exact and truly uneven sweeps: 0 wrong of 5,433 ([`rounded_steps.py`](../../cross_review/results/fifth_round/scripts/tabs/rounded_steps.py)) | Steps of 0.175 GHz stored in 0.1 GHz with two samples missing were read as 0.35 GHz in 1 of 1,000 random cases |
| **UPD-227**, Range Cal: time conventions that GRIM does not recognize | 43 spellings: Range Cal refuses the ones it does not know instead of taking them for `exp(+jwt)`, and coherent subtraction refuses opposite conventions in every spelling | |
| **UPD-228**, Plotting: a large plot is finished when another tab is opened | 0 wrong, before 4 ([`plot_while_away.py`](../UPD-228/plot_while_away.py)) | After **Clear** while a plot is being prepared, the status bar still says that it is being prepared |
| **UPD-229**, Assembly: [the eight faults of Codex's review](../../cross_review/results/assembly_codex/README.md) | All eight are gone. 50,689 random pairs of lines that do not overlap: none is refused ([`overlaps_random.py`](../UPD-229/overlaps_random.py), [`gap_outlines.py`](../UPD-229/gap_outlines.py), [`in_window.py`](../UPD-229/in_window.py)) | 41 short overlaps on winding curves are not noticed. Three variants of the fixes follow in UPD-231 |
| **UPD-230**, ISAR and Composite: samples weighted by their spacing | 1,869 random sweeps with mixed steps: the strongest false return is above -12 dB in 18 of them, before in 187; above -20 dB in 82, before in 852. Targets: 90% within 0.14 dB, before 0.44 ([`shown_area_random.py`](../UPD-230/shown_area_random.py)) | In sweeps whose steps are also irregular the shown area can be 15% or more too wide, with false returns outside the right one. The Plotting session corrects it |

UPD-230 also changes the noise: in sweeps with mixed steps it is about 1 dB higher, because fewer samples carry most of the weight. Images of even sweeps are the same as before. Times:
1,801 by 401 even samples 1.25 to 1.13 s, 1,601 by 401 mixed ones 0.97 to 1.13 s, 1,601 by 501 mixed ones 1.19 to 1.24 s.
