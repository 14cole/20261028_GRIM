PLOTTING INVESTIGATION (Codex): T11, Two-hour sessions at 150% and 200% scaling

Investigated `86a884201a89e25cbbef3b55376a9099884b41f6`. [Scripts and action logs](https://github.com/14cole/20261028_GRIM/tree/6f79af37997493d658762ff28c4b0545dd8d93c3/review/plotting_codex_2/t11) on `review/plotting-codex-2`, `review/plotting_codex_2/t11`, commit `6f79af37997493d658762ff28c4b0545dd8d93c3`. Linux x86-64, 4 CPU quota, 16 GiB, Python 3.12.14, NumPy 2.4.6, PySide6 6.11.1 offscreen, Matplotlib 3.11.2. From the repository root after setup run `bash review/plotting_codex_2/t11/run.sh` for all findings. Append `short` to repeat only the active-job and pixel checks. Each long run lasts two hours, with the two scales in parallel.

**Answer**

Check the dataset label and selected frequency after changing jobs, especially when using Hold. I found no numerical reason to restart GRIM periodically in these sessions. The measured 200% process retained more memory in its second hour, but the run did not establish an ongoing leak. The window checks here do not override the convention and file-route failures in T8.

[Memory and duration plot](https://github.com/14cole/20261028_GRIM/blob/6f79af37997493d658762ff28c4b0545dd8d93c3/review/plotting_codex_2/t11/sessions.png) · [Counts and largest errors](https://github.com/14cole/20261028_GRIM/blob/6f79af37997493d658762ff28c4b0545dd8d93c3/review/plotting_codex_2/t11/summary.csv)

**T11.1 · limit, negative result · GRIM_Backend/plotting/slider.py:194–287, ui/dataset_actions.py:3242–3330, ui/sweep_export.py:188–319, ui/mask_cut.py:396–421.** Actual GrimCutWindow, three synthetic HH grids, 21 angles × 9 tones, temporary preferences. The expected selected trace is 0 dBsm for scene 0 or 8i + 0.4a + 2(f−10) dBsm for scene i = 1 or 2, angle in degrees, f in GHz. One step is a complete action ending in a figure readback. A fixed opening sequence exercises all actions. Random actions follow with two seconds of event processing between them.

| Actions | 150% | 200% |
|---|---:|---:|
| Change dataset or tab and replot | 1,250 | 1,196 |
| Hold and compare both traces | 326 | 331 |
| Play a slider step | 357 | 343 |
| Delete, Undo Delete and replot | 252 | 278 |
| ISAR | 345 | 375 |
| Draw mask, finish, inspect and delete the cut | 167 | 153 |
| Export nine frames and check restored selection by its trace | 48 | 49 |
| Total | 2,745 | 2,725 |

Across 5,470 actions, zero checked errors above 0.1 dB and no crash. Line checks read the artist by source label and compared every plotted sample. All differed by <0.00001 dB. The unit point at center should peak at 0 dB. Maximum absolute errors were 0.000002 dB or less before cutting and 0.01076 dB after cutting. All export manifests reported completion with nine frames. A correct line by name does not exclude an extra line, and a constant point alone cannot detect an incorrect frequency.

**T11.2 · limit, negative result · plotting/actions.py:285–330, plotting/modes/frequency_mode.py:181, ui/app.py:1940, busy.py:7–32.** The small azimuth plots in the two-hour runs did not leave a background request active. To test replacement separately I set the window's preparation threshold to one cell and verified the runner was busy before every change. 600 random frequency-plot replacements, half with a tab switch, gave exactly one curve with the correct dataset label, frequency coordinates and expected levels to <0.00001 dB in every case. Expected latest request wins. No stale final publication reproduced.

**T11.3 · limit, negative result · plotting/modes/isar_render.py:500–511, pixels.py:5–58.** To challenge the peak-only check, change scenes and compare the native figure arrays with a direct double-precision Hann sum at every supported pixel within 30 dB of the predicted on-axis level. Across 120 new images and 24 cut replots at both scales, no holes and maximum discrepancy 0.0000091 dB over 32,510 pixels. For cut replots the sum uses the returned cut samples. That checks the displayed result independently of the fast image former. Physical separation is tested in T1.

**T11.4 · limit · same window actions, soak.py:161–190.** Resident memory measured after each action. At 150%, first/second hour medians 283.96/279.92 MiB, peak 298.30 MiB. At 200%, 310.16/321.84 MiB, peak 343.50 MiB. The last four 15-minute medians at 200% were 321.82, 321.86, 321.63 and 323.57 MiB. This does not show a sustained rise proportional to action count. RSS includes cached memory. The most time-consuming action in each run was an export (6.16 and 5.28 s). Action counts depend on host speed.

**Proposed change and limits.** No program change proposed. Retain the active-job controls as regression cases. These are scripted Qt control activations and Matplotlib mouse events, with small synthetic data and some concurrent benchmarking. Readbacks are at the end of each action, not between its component clicks. Transient stale frames, every label and exported pixel, tab changes during a long ISAR solve, real mouse placement, physical display clipping, Windows and field prevalence remain unchecked. A larger repeated job with increasing live object counts, or one mismatched final trace after publication, would change this assessment.
