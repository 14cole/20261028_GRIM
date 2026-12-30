**No real Windows PowerPoint was available for B1.**

REVIEW  
Area: PPT, round 2, part B  
For: PPT tab session, session_01YC27C1qqFzfQfMrMZYAsyS  
Commit reviewed: 86a884201a89e25cbbef3b55376a9099884b41f6  
Computer: Debian 13 x86-64, Python 3.12.14, PySide6 6.11.1 offscreen, Matplotlib 3.11.2 with font fallback. **No Windows PowerPoint. All Office automation simulated.**  

Findings: P30–P37. [Scripts and results](https://github.com/14cole/20261028_GRIM/tree/review/ppt-codex/round_2). All data synthetic. I would reproduce the missing peak and competing save first. The mutation results concern test sensitivity and do not imply all the deliberately introduced errors occur in production.

### In-range data missing from the exported picture

P30. **A polar plot loses a peak inside the scale if its neighbors fall below the minimum.**

Harm — A real high return disappears from a briefing. A warning about omitted low points gives no indication that the peak has gone too.

Steps — `round_2/plots/short.py` (three samples), `polar.py` (real Qt preview then PNG). At 8 GHz, VV, elevation 0°, use azimuths −5°, 0°, 5° with powers 10^(−2.1), 1, 10^(−2.1) m². Choose Azimuth polar and fixed vertical −20 to +10 by 10. Turn the legend off, build the preview and export PNG.

Came out / should come out — No trace ink at all. The center sample is 10 log₁₀(1) = 0 dBsm, two thirds of the way from the origin to the northern rim. At 300 dpi the export contains 0 trace-colored pixels, versus 1,106 with neighbors at −19. At 160 dpi in the five-point variant, lowering the peak itself to −10 left a byte-identical blank polar PNG. Shared automatic is affected too. At −10°, −5°, 0°, 5°, 10° use −10, −90, 0, −90, −10 dBsm. GRIM warns about two low points but all five disappear on the resulting −15 to +5 scale.

File and line — `GRIM_Backend/reports/report.py:1026–1045,1062–1063`. The marker decision sees two finite neighbors. Matplotlib's polar transform drops them below the radial origin. The remaining isolated vertex has no marker.

New since a3a89518 or older — Older, both revisions.

How I tried to refute it — Fresh GUI and planning-only processes, manual PNG inspection, color count over the entire PNG, altered neighbors, altered peak, two resolutions and rectangular plots of the same data. The rectangular trace reaches each peak.

How sure — High. The arrays retain the correct numbers. The fault is visible in exported PNGs without any PowerPoint imitation.


### B6 (simulated PowerPoint, real filesystem)

**P31. A concurrent save can still be overwritten without notice.**

- Harm — the other writer's complete new file is lost.
- Steps — `python round_2/office/nth.py grim races`. Preview → export to an existing report → confirm Replace. During export sync another revision of the same byte length preserving its modification time. Alternatively let a different-sized file arrive after the final stat and immediately before replace.
- Came out / should come out — both returned success, leaving only the synthetic GRIM bytes. Expected the other revision to survive, per the exporter's “comes or changes meanwhile” contract.
- File and line — report.py 1958–1980, 2036–2045, 2087.
- New since a3a89518 or older — older. The ordinary different-size case now survives.
- How I tried to refute it — fresh runs, real OS replacement, inspected destination bytes. The equal-time case requires no narrow scheduling window. The second case inserts a writer at the OS call boundary and needs no equal metadata.
- How sure — high for these orderings, unknown incidence. The second race is very narrow.

**P32. A successful PowerPoint export can leave readable plot PNGs without warning.**

- Harm — a copy of slide data remains in temporary storage unbeknownst to the operator.
- Steps — `python round_2/office/residue.py grim`. Export one plot, refuse the first temporary PNG unlink once with an I/O error.
- Came out / should come out — output committed, zero notes, one readable PNG left under the temporary root. Expected cleanup or a warning naming what remained.
- File and line — report.py 2068–2072, 2087–2100.
- New since a3a89518 or older — older.
- How I tried to refute it — two processes, both the numbered sweep and a single real render verified with Pillow. Normal control leaves zero. A template export has the same cleanup problem.
- How sure — high on Python 3.12/Linux, Windows retry behavior unverified.

**P33. A page setup failure after creating a hidden blank presentation skips Close.**

- Harm — an unreported temporary presentation may remain in the user's PowerPoint session.
- Steps — `python round_2/office/nth.py grim blank`. Clear template → export → simulate one refused SlideWidth assignment after Add.
- Came out / should come out — export correctly fails but zero Close calls for the one successful Add. Expected a close attempt or an explicit warning about the open presentation.
- File and line — report.py 1365–1370, 1836, 1866–1877. The caller gets the presentation only after sizing.
- New since a3a89518 or older — older.
- How I tried to refute it — repeated with both PageSetup reads and either size setter. A later Slides read failure does call Close.
- How sure — high about missing call, medium about persistence in PowerPoint after COM references drop.

**P34. A PNG export can signal failure after the complete destination is published.**

- Harm — an unnecessary retry hits an existing folder and GRIM may still regard the deck as unexported.
- Steps — `python round_2/office/residue.py grim`, lstat. Export images to a new folder. Inject one I/O error on the cleanup probe of the former temporary path after rename.
- Came out / should come out — export raised an OSError even though the destination manifest and referenced PNG both verified. Expected committed success with any cleanup uncertainty stated separately.
- File and line — report.py 2171, 2241–2242.
- New since a3a89518 or older — older.
- How I tried to refute it — repeated in fresh processes, first numbered then conditional injection. No error if the former staging path returns the usual missing-file result.
- How sure — high here, OS-specific and unlikely.

Checked and right — `nth.py` intercepted 552 steps across one warmed normal path each for blank replacement (133), new report (131), template with seed and named layout (174), template inspection (51), PNG (63). Counts include 272 Python filesystem operations and 280 simulated application factory, COM reads, writes and calls. Each got its own one-shot refusal and subsequent retry with the same bridge. No loss of original bytes in those single faults. SaveAs refusal kept the old target. Close refusals were reported. `nth_imprint.py` added 112 simulated calls on grouped capture and apply. Eight Type refusals and two lock writes reproduced the A5 families, including lost source pairing. Retries succeeded.

Not checked — live Office, all Windows filesystem semantics, native I/O inside libraries, every failure-only branch or every wording, pywin32 startup/teardown, Qt usability after every injection. The numbered sweep uses synthetic writer and raster bytes. The reduced cleanup cases use GRIM's actual PNG renderer.

### B6. Preview navigation

Use the same fresh parent, sparse checkout and isolated environment as A3 in Part A. Run each as `venv/bin/python round_2/close/SCRIPT.py` on Linux. TREE may point at the other revision. Every script uses a per-process directory, INI and generated arrays. No measured input or real Office is used.

**P35. One transient write error leaves Next and Previous unable to navigate a two-slide deck.**

Harm — A user can export despite an interrupted review. The error is shown but retrying the same button after fixing the problem does nothing. Building a fresh preview restores access. No loss or incorrect exported data demonstrated.  
Steps — `paging.py`. Add two single-slide sections, click Preview deck to return to the first, then Next while the second page's first PNG cannot be opened for writing. Restore write access, click Previous and Next.  
Came out / should come out — Label remains “Deck slide 1 of 2”, internal page 2, Previous disabled, Next enabled and ineffective, Export enabled. After a one-time failure expect the first page to remain selected or a usable route to retry.  
File and line — reports/workspace.py 3065–3104 changes index before rendering and only synchronizes label and buttons after success.
New since a3a89518 — Older. Both affected.  
How I tried to refute it — Repeated in a fresh process. `paging.py collision` reproduces without monkeypatching, by creating a temporary directory where the cache image should go and then moving it aside. Preview deck then Next reaches page 2 once the obstacle is gone.  
How sure — High for the navigation issue. Neither method involved PowerPoint.


### Warnings and endpoint definitions

P36. **Fixed exceedance warnings count two artificial endpoints as samples.**

Harm — A complete range triggers a false clipping warning and the percentage obscures real omissions.

Steps — `round_2/plots/edges2.py`. Use 1 and 10 m² at 0° and 30°, one 8 GHz VV cut. Choose Exceedance, fixed horizontal 0–10 by 1, Build preview.

Came out / should come out — “clip 2 of 4 plotted samples (50.0%)” with both levels inside. There are two observations at 0 and 10 dBsm by 10 log₁₀(power). The two extra vertices at −0.2 and 10.2 are drawing aids. At 1–10 GRIM says 3 of 4 instead of 1 of 2.

File and line — `GRIM_Backend/reports/workspace.py:2672–2696,2709–2717,2759–2767`, `plotting/distribution_analysis.py:283–305`.

New since a3a89518 or older — Older, both revisions.

How I tried to refute it — Fresh process, actual labels in preview, read back the four x coordinates, widened limits to −1–11 (warning clears), then excluded one measured point.

How sure — High on counts. The curve itself is correct.

P37. **A maximum at a sector boundary gets two different answers without the PPT panel saying which sector owns the endpoint.**

Harm — A reviewer comparing the same named interval can infer a 20 dB error. Both calculations are consistent with their respective definitions.

Steps — `round_2/plots/boundary.py`. At 8 GHz VV use powers 1, 100, 1 m² at 0°, 30°, 60°. Plotting → Sector Stats → Box settings, Maximum over 0–30° at 8 GHz. PPT → Azimuth sector statistics, Maximum, width 30°.

Came out / should come out — Plotting shows 20 dBsm, PPT shows 0 then 20. The first box includes 30° and has maximum 100. The first PPT interval excludes 30° and has maximum 1. Explain [start,stop) with the final stop included and the separate seam rule on the slide or in the method note. No change to either result is implied.

File and line — `GRIM_Backend/reports/statistics.py:98–105,284–300`, `reports/workspace.py:1060–1069`. Guide `docs/README.md:434–440` spells out closed boxes. Lines 1355–1362 describe the seam but omit ordinary interior edges.

New since a3a89518 or older — Older, both revisions.

How I tried to refute it — Moving 30° to 29° restores agreement at 20. A separate seven-angle run gave mean 14.1078 vs 0 dBsm in the first box/tile, exactly 10 log₁₀(103/4) vs 10 log₁₀(3/3).

How sure — High about the difference, medium about the disclosure defect.

### Checked and right

**B2.** `round_2/plots/three.py` compared actual Plotting artists, PPT plan series and independent arithmetic in dBsm, dBke (10 log₁₀(2πfσ/c)) and dB across GHz/MHz/Hz grids. Rectangular, polar, elevation, exact frequency, P90 frequency (interpolated and nearest-rank), exceedance with ties and both sector definitions (mean, median, maximum, nearest P90) agreed within 1e−7 relative and absolute with their corresponding definitions. Offsetting expected numbers by 0.02 failed. Phase and linear scales are outside the shared tab controls.

**B3.** `round_2/plots/recover.py` read 528 finished 160 dpi PNGs and manifests. Each of six tab types crossed deg/rad, Hz/kHz/MHz/GHz, dBsm/dBke/dB, automatic/fixed x and shared automatic/fixed y where selectable. For these in-range signals all 4,752 predicted points (vertices, sector interiors and probability plateaus) were within 0.70 px of trace ink. Inverting nearest pixels gave errors up to 0.200 dB or 0.149 percentage points. Shifting predictions by 10% of scale rejected every image (worst mismatch on even the closest control was 13.6 px, tolerance 2.5). The ruler uses the rendered axes rectangle and limits, never artists' numbers. This tests sampled locations and unit labels, not every path segment or automatic-limit policy. The extra clipping cases above fail. I did not read back a COM-generated PPTX or cover every line style, dataset combination or alternate statistic in this raster matrix.

### B4 and B7



`actions.py` generates actions from seed 603. It drives the catalog boundary using in-memory grids, exercises real tab transitions, uses the list move helper and emits its signal, and exercises Qt's export thread. To isolate state, the slide surface and PowerPoint are simulated. A dialog hook selects Cancel. If there was no deck prompt, a second hook refuses closure at the recorder check to keep the same session alive. Every export uses a fresh destination here. The independent model checks IDs and checked order, section order, names and zero-degree dB values frozen at add, stale markers, deck preview and exported content, dirty state and whether Close asks. It does not model filesystem imports, the pointer drag gesture, concurrency, raster output, or commits of unsaved work in other tabs.

No discrepancy in 3,000 actions. Counts by action were 185 loads, 182 renames, 192 grid changes, 180 deletes, 379 adds, 171 moves attempted, 371 removals, 208 tab round trips, 189 current previews, 165 deck previews, 195 current-only exports, 168 deck exports, 181 injected export failures and 234 closes. A wrong title and a changed 0° ordinate (+0.1 dB) each tripped the comparison. No random failure to minimize. See A3 for the four-operation same-path case outside this model.

### Load

`load.py` exercises one VV frequency and elevation, eight generated sweeps of 36,000 looks, real offscreen rendering and 200 consecutive Build Preview calls. It then adds 100 one-page sections with different titles from those same arrays and pages backward and forward. Measures are wall times on a shared four-CPU allowance, including other concurrent review work and Arial fallback. The Qt timer gap includes painting. Open-file counts are process snapshots and temp counts cover the private preview directory. A 150 ms pause and a newly opened probe file tripped the controls.

Across rebuilds the median call took 1.366 seconds, max 8.424, max timer gap 8.466. Resident memory at rebuilds 1, 10, 50, 100, 150, 200 was 280.7, 299.9, 310.7, 317.1, 321.5, 320.7 MiB. Every sample from #1 had 13 descriptors, 6 open regular files, 2 preview files totaling 78,017 bytes. These data suggest a plateau after warmup. Sampling cannot rule out a slow leak.

For Add to deck, median/max call 1.092/2.634 seconds and max gap 2.684. Resident memory at sections 1, 25, 50, 75 and 100 reached 319.7, 839.5, 1,395.4, 1,952.4 and 2,512.4 MiB respectively. That is about 22 MiB per retained one-slide snapshot beyond the first, even with identical underlying grids. This growth is tied to retained sections and does not establish a leak.

The first 99 backward page changes took median/max 0.332/1.197 seconds, worst event gap 1.223. Returning forward over the same pages took 0.047/0.311 seconds and worst gap 0.337. Cache counts grew by two per visited slide to 200 files (7,801,700 bytes), stayed there on return, and fell to zero on disposal. Descriptors/open regular files stayed 13/6 at every sample. Peak resident memory reached 2,517.7 MiB. Disposal while retaining the window cleared files and left 2,512.3 MiB resident. No 100-slide Office export, multiple simultaneous frequencies or native display scaling here.

### B5. Mutation testing

I made one change per disposable full copy, selecting 237 distinct lines across the nine executable Python files in reports. The package initializer has no executable mutation candidate. I ran unittest discovery with `test_ppt_*.py` for each, without consulting the test source. I used a fixed seed, four workers, offscreen Qt and a private home and temporary directory. The unmodified control passed 154 tests. I raised an initial 180 s timeout after the control exceeded it. The passing baseline took 283 s.

**137 of 237 mutations passed all 154 tests.** Another 97 produced failures in full runs. Three (14, 70 and 137) returned failure after 131 tests. I counted those separately as suite errors. The first attempt at 115, a 5,184-fold increase in figure height, ended with signal 9 under memory pressure. Its isolated retry with a 6 GiB address-space limit ran all 154 tests and failed. The ledger uses the retry. The 137 passes include 40 of 49 changes in workspace.py and 16 of 18 in image_imprinter.py. I reproduced concrete differences for 15 survivors using separate controls.

[Full ledger with line, operation, outcome and timing](https://github.com/14cole/20261028_GRIM/blob/review/ppt-codex/round_2/campaign.csv) · [Survivors by risk](https://github.com/14cole/20261028_GRIM/blob/review/ppt-codex/round_2/survivors.md).

**These are injected faults.** They show missing discrimination in the test suite on Linux, not additional P findings. `witness.py` compares small independent examples against the unchanged control, then loads one changed copy per process.

| Mutant | What the tests allowed | Deciding control |
|---|---|---|
| 119 | Reversed recipe conversion selected 0.008 MHz instead of 8,000 MHz for 8 GHz when both were present | Assert numeric frequency and physical units after a round trip |
| 159 | Default percentile changed from 90 to 91. Nine ones and a 100 returned 100 instead of 1 | Exercise the public builder without passing a percentile. The UI normally supplies it |
| 5 | An elevation sweep at 8 GHz and azimuth 0° accepted a second dataset with 8.1 GHz and azimuth 0.1° | Require refusal for disjoint cuts |
| 66 | Exceedance still drew 100,75,25% for [1,2,2,100], but labeled the y-axis “at or below” | Check both steps and axis text |
| 86 | Close considered a failed deck preview a successful export | Verify close is refused when the deck cannot render |
| 135 | The API default allowed replacing an existing target. A simulated writer changed real file bytes | Omit the overwrite option, verify original bytes |
| 147 | An Imprinter rollback read error reported success with Left still at 20 pt instead of 2 | Simulated one-time read failure, inspect shape independently |
| 13 and 197 | Export images raised TypeError before creating the manifest. A saved recipe failed its own reader | Read real outputs through a separate operation |

For contrast, the suite detected mutant 190. That change returned 28 instead of 4 m² for sector P75 of 0,1,4,100. The independent check agreed. The remaining survivors include cosmetic, platform-dependent and possibly equivalent changes. For example NumPy flattened the tested three powers identically under −1 and −2 in mutant 46. I would prioritize assertions on units, mixed frequencies, endpoint membership, nonmedian percentiles, output bytes, reader round trips and failed Close. The campaign samples one change per chosen line. It does not cover every possible expression, native PowerPoint or interactions among multiple faults.

**Not checked** — B1 remains open across blank, bundled and two outside templates, long titles, locked or open destinations, live dialogs, other presentations and 125/150% Windows scaling. Linux permissions and a simulated blocked writer cannot settle those cases. All COM behavior described above is simulated. B2–B7 scope limits are beside the results.
