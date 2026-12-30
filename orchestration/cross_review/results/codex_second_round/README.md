# Codex's second round of reviews, December 29 and 30

Codex reviewed `main` 86a88420 (Plotting, PPT, Assembly, FREDDY), GHOST's update fa05ec33 and the open PO Solver updates (c7edff98) once more, in 83 comments on [issue 81](https://github.com/14cole/20261028_GRIM/issues/81) up to 01:46 UTC on December 30. I read them all, repeated what they call a fault, and passed the confirmed ones on to the sessions, one message each. This page holds the results. Numbers marked "Codex" are not repeated. Nothing in GRIM was changed by it.

## Confirmed and passed on

### Plotting

All four are corrected in `main`: 1, 3 and 4 with [UPD-246](../../../reviews/UPD-246/README.md), 2 with [UPD-248](../../../reviews/UPD-248/README.md).

**1. A sweep joined from parts with different frequency steps shows false copies of targets once a few samples are missing** ([T7](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203352320), [T9](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203494632)). Take looks with 5 MHz steps and looks with 10 MHz steps in one file. GRIM limits the shown range by the coarser steps, so that no false copy is drawn, and weights the samples of each part. Both rest on `support._patterns`, which only groups looks that hold exactly the same samples. A few random holes make every look different, and the coarse looks are taken for fine ones with holes.

| | `main` | Trial |
| --- | --- | --- |
| 8 coarse looks with one more hole each: range shown, false copy | ±7.48 m, copy at -0.07 dB | ±3.74 m, no copy |
| Random joined sweeps with 0.2% missing: a coarse look taken for a fine one | 497 of 677 | 0 |
| The same with 1 to 5% missing | 2,473 of 2,500 | 0 |
| 8 to 12 GHz in parts of 0.12° and 0.6°, 3% missing: strongest false return beyond three cells, 10 cases | -18.6 dB (median) | -36.1 dB |
| The same without missing samples | -34.4 dB | -39.1 dB |

Trial: rows that hold nearly the same samples (three quarters of them) belong together, and a part takes the samples that any of its looks holds. It stands in [`trial_plotting.diff`](../sixth_round/scripts/trial_plotting.diff) of the sixth round. Scripts: [`joined_holes.py`](scripts/joined_holes.py), [`joined_two_cases.py`](scripts/joined_two_cases.py), [`joined_missing.py`](scripts/joined_missing.py).

**2. Dataset names with dollar signs** (found while repeating P28, [script](scripts/dollar_names.py)). Matplotlib reads text between two dollar signs as a formula. With a dataset named `cost $A__B$` title and legend are missing in every plot of the Plotting tab, and the status bar still says that the plot is updated. `run $5 to $6` is drawn without its dollar signs. GRIM draws no formulas in its labels. The PO Solver tab and parts of the PPT tab already guard against it.

**3. The time sign is lost if it stands only in `amplitude_convention`** ([T8](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203517283)). Offset, a phase shift and a move drop that field (`datasets/metadata.py`, `_response_independent_extra`). An ISAR target at (+0.195, +0.294) m then stands at (-0.195, -0.294) m, and coherent sums are up to 6 dB off. GRIM's own files carry the sign in other fields, so only foreign files are hit.

**4. The memory limit chosen in the ISAR window isn't used for one step of a Composite** ([T10](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203656282)). In `plotting/modes/isar_render.py`, about line 345, `_composite_geometry` is called outside of `compute_memory_policy`. With 6 GiB chosen the image is still refused at 2 GiB. I confirmed this one in the code, not with a run.

### PPT ([part A](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203243299))

P23 to P27 are corrected in `main` with [UPD-245](../../../reviews/UPD-245/README.md), P28 with [UPD-248](../../../reviews/UPD-248/README.md).

- **P24. A deck can be lost without a question.** Export a deck, export other plots over the same file, close GRIM: no question, although the deck stands in no file anymore. `has_unexported_deck()` compares only the list of slides.
- **P23. Close can hang.** "Export deck" in the question before closing waits for PowerPoint with a wait cursor and has no way out if PowerPoint never returns.
- **P25. Imprint: a picture whose type can't be read is skipped**, and the next one gets its settings. The message is "Skipped 1 non-picture shape(s)".
- **P26. Imprint: a refused change of the aspect lock isn't noticed.** A picture gets 300 instead of 100 points wide with the message "Imprinted 1 picture(s)". After Undo the lock can stay off while the message says that everything is as before.
- **P27. The notice on frequencies left out** names 10 GHz where 10.0000004 GHz was left out.
- **P28. Dollar signs in names** block the preview and the export of pictures, or get lost.
- P29, optional: the warning about uneven steps misses fine patches that repeat (576 looks).

### FREDDY

All of this is corrected in `main` with [UPD-244](../../../reviews/UPD-244/README.md).

- **F30. A damaged Touchstone 2 file is read only in part, without a word** ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203553212), [script](scripts/touchstone_cut.py)). A row of five numbers in the middle ends the reading: 2 of 7 rows are used. A file that ends too early gives 5 of the 7 frequencies that it names. `[Number of Frequencies]` is ignored, and a short row is taken for the start of the noise data.
- **F38. The comparison table beside "Tolerance envelope" depends on a grayed-out box** ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204069159), [script](scripts/freddy_table.py)). The same design reads -10.193 dB with a margin of +0.193 dB, or -9.402 dB with -0.598 dB, depending on what was chosen in another view before. The table doesn't say which.
- **Two sentences of the guide.** Export IBC CSV is not available on the "Coating …" views that the steps name just before it (F39). The message on added rows gives the number of unresolved intervals, not which ones (F32).

### Assembly

Both are corrected in `main` with [UPD-247](../../../reviews/UPD-247/README.md).

- **R13. "Use in Assembly" for the same, unchanged PO result clears the body's turn and the entered looks**, without a question ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203301943), [script](scripts/same_body_again.py)).
- **3.5, low priority. A shallow, wide ring (0.5 mm deep, 40 mm wide) just before a flare, beside a deep gap, isn't found**, so it can count twice ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203560893)). With one more point on the outline it is found.

### GHOST

All three points, with the sentence on narrow seams below, are corrected in [UPD-243](../../../reviews/UPD-243/README.md), which is in `main`.

- **5.1. A wrong sign in the guide** ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203367269)). `NUMERICAL_METHODS.md`, about line 233, must read `k0^2 (alpha - 1) + (1 - 1/beta) s^2`. The code has it right.
- **8. A test's helper divides by zero** for a groove with an opening of 9 degrees ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203494770)). None of the tests uses that angle.

### PO Solver

- **R11. The round body is found 4 to 105% too thick in 31 of 500 one-piece bodies with fins** ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204914975), [script](scripts/round_survey.py)). It is [the first point of my page on UPD-216](../fifth_round/po_solids.md). With the change proposed there, all 500 are right. The session's correction (2ef97cb7, in [UPD-216](../../../reviews/UPD-216/README.md)) finds all 1,720 right.
- **R8. Bounces on flat fins with shallow bevels.** The PO Solver session found the cause, and I confirmed it with a calculation of my own: see [the page on Codex's first PO review](../po_codex/README.md).

## Narrow seams in wide panels (GHOST, item 1)

[Codex](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8205362680) solved panels with a filled seam and the same panel without it, and took the difference, as line parts do. Repeated with fine meshes of my own ([script](scripts/seam_in_panel.py)):

| Panel and seam (width × depth) | | Return of 1 m of seam | Against the panel | Largest error |
| --- | --- | --- | --- | --- |
| 1,115 × 152 mm, seam 0.5 × 1 mm, 3.02 GHz | VV | -50 dBsm | -82 dB | **-8.1 dB** |
| | HH | -75 dBsm | -107 dB | +6.7 dB |
| 620 × 95 mm, seam 0.5 × 10 mm, 2.97 GHz | VV | -25 dBsm | -52 dB | 0.0 dB |
| | HH | -75 dBsm | -102 dB | +5.4 dB |
| Seam 0.1 × 4 mm, 3 GHz | VV | -52 dBsm | -78 dB | -0.1 dB |
| | HH | -100 dBsm | -127 dB | +15.5 dB |
| Seams 1 × 22, 3 × 14 and 1.5 × 3.4 mm, 2 to 10 GHz | both | -70 to +9 dBsm | -82 to -19 dB | 0.2 dB |

**Cause.** From 512 elements on, the first mesh is eight times coarser. The panel with the seam and the panel without it then get different meshes on the outside, and their small errors decide a difference that lies far below both.

**When it matters.** In [80 random panels](scripts/seams_random.py) up to 13 wavelengths wide, with filled seams 0.1 to 1.5 mm wide and 0.5 to 6 mm deep at 2 to 10 GHz, VV was never more than 1.6 dB off. HH was more than 3 dB off only where the seam's return lies 100 dB or more below the panel's. So usual seams are right. It is a limit, and GHOST's guide names it since UPD-243. Codex's remedy, the same outer mesh for both solutions, was right in all of its 34 cases and saved 7% of the time (Codex). That would be something new, for the owner to decide.

## GHOST, third round, on UPD-264 and on narrow gaps (December 30)

Four comments. Items 1 to 3 are about [UPD-264](../../../reviews/UPD-264/README.md), item 4 about gaps in 2-D.

| | Finding | Repeated here | What happens |
|---|---|---|---|
| [Item 1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230827475) | "Fastener in a flat skin" agrees with Codex's own infinite-plane solutions: a dome of 0.15 wavelengths within 0.53 dB in VV and 1.52 dB in HH, a metal core in resin within 0.55 and 1.07 dB | It fits my own 13 checks at 10 GHz with other references: within 1.3 dB in VV and 2.1 dB in HH up to 80 degrees off the normal, most of them within 0.6 dB | Nothing |
| Item 1, second part | In a skin whose only layer has eps x mu = 1, VV exactly along the skin comes out as nothing instead of a number | Confirmed: the formula divides 0 by 0 there. While I checked it I found that light coatings are off at other looks too | Both go back to the GHOST session with a remedy |
| Item 1, third part | The four plates can't see a wave that the coating guides with an index of 1.5, because their radii differ by a third of a wavelength | Only in signals made up for it. In four real coatings that guide a wave of index 1.25 or 1.5 the plates don't fit each other and GHOST refuses. With that limit lifted, VV is up to 33 dB off, so the refusal is right | Nothing |
| [Item 2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230455751) | The mesh check solves only the smallest plate a second time. An error planted on a larger plate can pass, up to 5.4 dB | No real run failed, neither Codex's nor mine | Nothing: four finer plates would take about twice as long |
| [Item 3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230642858) | The angle by which each material's equations are turned jumps where two materials have the same eps x mu. In a very weak example of two coats, on a coarse mesh, one look moves by 19.9 dB | The mesh check refuses both of Codex's cases | Nothing |
| [Item 4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230557582) | The mesh without the gap has no corners where the gap's corners are, so that the difference of the two runs holds a little of the panel's own error | [`two_points.py`](../../../reviews/UPD-252/two_points.py), a gap 0.1 mm wide and 4 mm deep in a panel of 620 mm, 2.95 GHz: HH up to 4.2 dB off, with the gap's two corner points in the drawing without it 2.6 dB. Five other gaps: at most 0.5 dB either way, and VV never more than 0.01 dB | A sentence for the guides: keep the gap's two corner points in the drawing without the gap |

## Looked at, no fault or a known limit

**GHOST**

- [Item 2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203637408): deep nulls in HH can be far off although the mesh is accepted, 3.2 dB at 59 dB below the peak and 28 dB at 85 dB below. None of 200 random drawings missed 3 dB within 56 dB of the peak. The check looks at the whole pattern.
- [Item 3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203170531): line parts with a coating or a filled groove miss 3 dB from 25 to 30 degrees of slant on, at 10 GHz. The guide names the size for bare metal (2.5 dB at 30 degrees), and "Correct slanted looks" is for bare metal only. Since [UPD-254](../../../reviews/UPD-254/README.md) the box works for filled gaps too, and for VV only.
- [Item 5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203367269), [item 13](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203773551): one impedance for a coating on a thin cylinder (5 mm radius, 2 mm coating) is 17 dB off, and a coated cylinder drawn with 16 straight sides 21 dB in a deep VV minimum. With 128 sides it is within 3 dB.
- [Item 6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203696337): a selection of GHOST's tests noticed 125 of 302 faults put in on purpose, nine further checks 46 more. An idea for more tests, no fault in GHOST.
- [Item 11](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204128481): interpolating a sweep between solved frequencies is three times faster but misses resonances. Codex advises against it. [Item 12](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203895232): smaller memory blocks for round bodies, 550 to 202 MiB in a trial, time not measured.
- [Item 15](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203795340): a displaced line response loses up to 0.45 dB halfway between looks that are 3 degrees apart.
- [Item 7](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203782948) (10,000 random drawings), [item 9](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203061209) (the check of the fast solver) and [item 10](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203723606) (strips up to 500 wavelengths): nothing found.

**Plotting**

- [T1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203141941), [T2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203302114), [T4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203235009), [T5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203274124), [T6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203351165), [T12](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203411765): how far masks, line parts, sector statistics and image levels can be trusted, and ideas for further checks. No fault.
- [T3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203176833): 5 dB more over 18 of 360 degrees still gives a score of 85 and "95% within 0 dB". That is what a percentile does. The difference curve shows it.
- [T7](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203352320): the earlier corrections hold. T8.3: Simple CSV, PTM and PIO don't carry the direction of V, so VH can cancel in a sum. T9.3: a fit instead of a weighted sum gives cleaner range profiles for scattered missing samples, but can erase a real target.
- [T10](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203656282): Mask Cut refuses very large images (721 × 401 full size would need 33 GiB) with a message.
- [T11](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8206028333): two sessions of two hours at 150% and 200% scaling, 5,470 actions, no error and no growing memory.

**FREDDY**

- F22, F29: one impedance for a layer on a tight cylinder (0.23 wavelengths) is up to 6.9 dB off. The guide says that it is no promise for a body.
- F23 to F25, F27: in stacks of nearly lossless quarter-wave layers the tolerance search, Verify, Inverse Design and the exported rows can miss a very sharp resonance, up to total reflection. Such stacks reflect by design, and the results aren't called certified.
- F28, F34, F36: material or project files replaced during a run or damaged by hand. Damaged project files are refused since [UPD-255](../../../reviews/UPD-255/README.md), which also adds the test of the mixing rules that [T11 of Codex's FREDDY review](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204069159) asked for. F35: a two-ingredient search with 2 to 6 samples can miss an end. With the default of 400 all runs agree. F37: a message is missing if an impedance gets infinite only for two tolerances at once.
- F26, F31, F33: suggestions.

**Assembly**

- [Part 1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203307819), [part 2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203399339): parts close to each other influence one another. GRIM adds them without that, as the guide says.
- [Part 3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203560893), 3.1 to 3.4: two windows that build or save the same vehicle at the same moment, files replaced with the same size and time.
- [Part 4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8205275219): a build with 5,000 fasteners in a regular grid could take 10 instead of 71 minutes. With smaller parts lists the gain was 1.2 to 1.5 times. An idea, not planned.

**PO Solver**

- Comparisons with full wave and with measured models of the University of Texas at Austin (R1 to R7, R10, and most of the third round). PO alone misses 3 dB on a little more than half of the looks of small aircraft models. Changes between designs come out in the right direction in 59 to 64% of the looks at 1 GHz. None of the extra quantities that Codex tried tells which looks are wrong. These are limits of PO.
- [R5, third round](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8205621866): a step just below a tenth of a wavelength. If another frequency is added to the run, single looks move by up to 13.5 dB, for steps up to 0.06 mm below the limit on a 2.2 m long body ([script](scripts/one_step.py)). Passed on as a small point: ask at the limit itself, as Codex's trial does. Corrected in [UPD-235](../../../reviews/UPD-235/README.md) (5adcd264).
- [R7, third round](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8205813103): splinter triangles beside the tip of a fin. The edge isn't lost, it runs on the inner side of the splinter, 0.07 to 0.14 mm away. The field moved by at most 1.4 dB, 43 dB below the peak (Codex).
- [R8](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8205014310), [R9](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8206042415): turned and mirrored bodies give other weak bounce returns. With the change for flat fins (above) there are fewer. The further trials make the results repeatable but not more accurate.
- R9: coated spheres of 8 to 50 mm radius: 5 of 30 more than 3 dB off because one impedance stands for the coating. R12: the compiled phase integral saves a quarter of the time for three small fins (Codex). R13: "Use in Assembly" and "Show in Plotting" take the runs that the plot shows, by design.
- [Zero ohms and many frequencies](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203666064), [mesh import](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203528055): right.

## Start

    export PYTHON=python            # a Python with PySide6, NumPy, SciPy and Matplotlib
    QT_QPA_PLATFORM=offscreen $PYTHON scripts/dollar_names.py CHECKOUT KIND OUT.png NAME
    $PYTHON scripts/joined_holes.py CHECKOUT SEED SECONDS
    $PYTHON scripts/touchstone_cut.py CHECKOUT CASES
    $PYTHON scripts/round_survey.py CHECKOUT CODEX_R11 trial|none wrong|FIRST-LAST
    $PYTHON scripts/seam_in_panel.py CHECKOUT D 3.02 A 2.97
    $PYTHON scripts/one_step.py CHECKOUT 3.4 1.0 40 1.2
