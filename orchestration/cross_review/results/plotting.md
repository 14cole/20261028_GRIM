# Plotting and ISAR: the 14 findings, repeated

[Report](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8085933612) on `3a7772b8`. The numbers are those of the report. Scripts: [`plot_findings.py`, `plot_findings2.py`, `plot_findings3.py`, `plot_f7.py`, `plot_compare.py`, `sentri_beside_po.py`, `two_numberings.py`, `way_around.py`, `ranks.py`](../scripts).

## Wrong results in normal use

**5. Files that count azimuth differently: half of the turn is left out. Confirmed, wider than reported, and the one that matters most. Older than the updates.**
One file counts from 0 to 355°, the other from −180 to 175°. Only azimuths with the same number are used, which is half of the turn. A test with a SENTRi table and a PO run, both read from their files, with one side of the body 20 dB off:

| Plot | What it shows |
|---|---|
| Azimuth, rectangular and polar | the second curve with 36 of its 72 looks, "plot updated" |
| CDF | the second curve from half of its looks |
| RF Compare | "Overall match: 100.0/100 … Statistics range: 0 to 355 deg". Numbered alike, the same files get 8.9/100 |
| Delta Map | gray cells and "72/144 paired cells" |

Which files count how: SENTRi and CST tables are loaded as −180 to 180°. The button "SENTRi El→GRIM" then turns them to 0 to 360°. The PO Solver proposes 0 to 359° and keeps what is typed in. So a converted SENTRi table and an ordinary PO run fit together, and all four plots are right for them. A measurement or a run from −180 to 180° beside either of them is not.
**Until this is corrected:** choose both files and press "Wrap" with "[0°, 360°)". After that the azimuth plot has all 72 looks of both files, and RF Compare is right.
Cause: the lists hold the numbers of the active dataset, and `common_axis_indices` and the plots compare numbers. `periodic_azimuth.py` has the functions for the shared rule (`common_directions`, `same_direction`). Expected: 350° and −10° are one direction in every plot.

**2, 3 and 12. The body frame gets lost, and the ISAR image turns. New functions with gaps.**
Before the updates the ISAR images of SENTRi, Assembly and round-body files were all turned like this, so nothing got worse there. But two images of the same body can now disagree.
Without its frame a point at (0.18, 0.06) m is shown at (−0.06, −0.18) m. No message. It happens after:
- **2. Range Cal** of a file with a declared frame. Confirmed. The samples are the same, but the text of `phase_reference` is a new one, which `source_frame.py` doesn't know.
- **3. Coherent + or Join** with files that word the same frame differently. Confirmed, narrower than it looks: only GHOST's round bodies have the other wording. SENTRi, PO solver and Assembly files keep their frame when they are combined, checked with a real PO result.
- **12. Saving as CSV and loading again.** Confirmed: the range law isn't kept. None of GRIM's own producers writes that law, but the CSV also drops `complex_field_domain`, by which GRIM knows GHOST 2-D files. So a GHOST 2-D file loses its frame in a CSV, and did so before the updates. SENTRi, PO solver, Assembly and round-body files keep theirs.
- **14. Swap Elevation/Azimuth** does the opposite. Confirmed: the file still claims the body frame although azimuth is now the old elevation. The operation drops the other declarations about angles, so it should drop this one too.

**8. The first look of a closed sweep is missing. Confirmed, older than the updates.**
With no value at 0° but one at 360°, Align gives no value at 0° and Overlap leaves the direction out. The shared rule says that the repeat fills such a hole.

**6. Sweeps longer than one turn in RF Compare. Confirmed, older than the updates.**
Looks beyond 360° are left out: two files that differ by 20 dB only from 360° on get 100/100. The shared rule says that every look counts there.

**1. Ratio first, then Wedge → Conic. Confirmed, came with an update.**
VH and HV of a complex ratio are turned by 180°. In the other order they are right, and before the updates both orders were. The level isn't affected.

**4. Full circle by backprojection. Confirmed, came with an update.**
With a declared frame and the default center, the closing look at 360° counts instead of the one at 0°. The shared rule says the first one. It shows only when the two differ.

## Small

- **7. Comparing saved ISAR images.** Confirmed: files that declare opposite range laws are compared, with differences up to 106 dB and no message. Only a script can reach this (`compare_images`).
- **9. Percentiles.** Confirmed for a few unusual ones, older than the updates: with 100 samples P7, P14, P28, P55 and P56 are one rank too high. P5, 10, 15, 20, 25, 50, 60, 70, 75, 80, 85, 90, 95 and 99 are right for every number of samples from 1 to 20,000. Cause: `np.ceil(q * count)` after a rounded product.
- **10. CDF in sectors, in radians.** Confirmed: a closing look stored as 6.283185 counts twice, 73 looks instead of 72. The other counts use the shared tolerance.
- **11. Extreme levels.** Confirmed, came with an update, but only for results beyond about 3e38 m² or below 1e-45 m². Lowest priority.
- **13. A file with exp(−jωt) and exp(−j2kR).** Confirmed: Azimuth vs. Downrange and ISAR show such a file mirrored without the message that they give for the other odd pair. The two declarations contradict each other, so this is rare. Older than the updates.
