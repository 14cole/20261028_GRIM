# Sixth skeptical review: the updates of the tabs since UPD-221

One reviewer. Apart from their authors and the orchestrator nobody has looked at these changes together. Before: `main` 77ac60b6. After: `main` 3c0c7271 with UPD-239. In between: 57 files outside the tests, 1,440 lines added and 499 taken out.

In the order of importance:

1. **ISAR images, Composite, Mask Cut and Azimuth vs. Downrange** (UPD-226, 230, 233, 234, 236 to 238). Samples are weighted by their spacing, rounded and irregular sweeps are read in new ways, the shown area is an outline calculated look by look, Composite forms its looks with fillers and an even spacing, and the status line says when a sweep was treated as rounded. Code: `GRIM_Backend/isar/` (`support.py`, `backprojection.py`, `mask_operator.py`, `masking.py`, `geometry.py`), `GRIM_Backend/plotting/modes/isar_mode.py`, `az_vs_range_mode.py`.
2. **Numbers in Plotting** (UPD-228, 233, 234, 239): Waterfall averages, Measure and markers, "95% of points within", weighted medians, average phase differences, 0 and 360 degrees counted once, large plots while another tab is opened. Code: `GRIM_Backend/plotting/` (`image_analysis.py`, `markers.py`, `distribution_analysis.py`, `actions.py`, `modes/compare_mode.py`), `GRIM_Backend/ui/engineering_analysis.py`, `inline_engineering_analysis.py`.
3. **Range Cal and time conventions** (UPD-227): `GRIM_Backend/datasets/metadata.py`, `phase_conventions.py`, `calibration.py`.
4. **Assembly** (UPD-225, 229, 231): the line "The vehicle has changed since this build.", lines that share a stretch, shallow grooves, one scale per frequency for parts in place, copies of a vehicle. Code: `GRIM_Backend/assembly/` (`built_from.py`, `calculation/mirrored_placements.py`, `ring_gaps.py`, `pieces.py`, `placed_response.py`, `vehicle_copy.py`).
5. **PPT and FREDDY** (UPD-222 to 224): the question before GRIM closes with a deck that was not exported, the notice "Setup changed since this run.", which design wins in the tolerance search, no second warning. Code: `GRIM_Backend/reports/deck.py`, `tools/FREDDY/ibc/inverse_workflow.py`, `analysis_workflow.py`, `robust_design.py`, `ui.py`.

**What counts most:** wrong numbers without a word, then lost data, then a run or a plot that stops, then wrong or missing messages. A target that moves, vanishes or appears; a level off by more than 0.5 dB with the default method; a valid sweep that is refused or takes much longer than before.

**Think of data that the authors didn't try:** sweeps from other tools (steps in radians or MHz, stored with 32 bits or few digits, sorted downward, starting at 180 or -180 degrees), two sweeps joined, missing looks and frequencies in blocks, one or two looks or frequencies, very wide and very narrow sweeps, several elevations and polarizations, power-only data, datasets that differ in all of that and are plotted together.

The rules of the earlier rounds hold: repeat every finding with a script of its own, compare with the version before, and give the numbers. Say for each whether it is new or as old as the version before.

Known, not a fault:

- **ISAR.** Fast PFA reads targets away from the center up to 14 dB low in wide sweeps, Accurate PFA in few images up to 9 dB. Few looks at irregular angles leave high false returns. Exact sweeps of about 30 or fewer looks with four or more missing can be taken for rounded ones. One direction missing in every pass splits the image. Noise is about 1 dB higher in sweeps with mixed steps. Mask Cut: a cut beside a much stronger neighbor, and the loss between pixels, are limits that the guide names; loaded masks are not mirrored by the flips. A whole circle in steps of 0.05 degrees takes one to two minutes as a Composite.
- **Azimuth vs. Downrange.** With frequencies that scatter around even ones by up to 10% of a step the false returns are at -25 to -32 dB. Steps of 0.175 GHz stored in 0.1 GHz with two samples missing were read as 0.35 GHz in 1 of 1,000 cases.
- **Assembly.** Slanted looks beyond 60 degrees with a short line, a look exactly along a line, coarse chords, no coupling between parts. On coarse tubes at elevation exactly 0, parts on top are lost from one side at half the places.
- **FREDDY.** A file that changes while FREDDY stays in front is noticed when the page is drawn again.
- **PPT.** Real exports need Windows with PowerPoint.
- In a mean, "n" in a legend counts the dataset's own selected directions.
- Numbers use a decimal point only. Older file formats of Assembly and the PO Solver are not read.
