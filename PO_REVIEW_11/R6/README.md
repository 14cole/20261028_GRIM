# R6 · Are the 1 MHz jumps physical?

**Both smooth controls stayed within 0.38 dB of their 10 GHz levels at the two 1 MHz offsets, while the higher-order 330-interval polygonal solver jumped by over 3 dB on six of the eight distinct oblique changes.**

[Frequency plot](frequency.png) · [9.999 GHz](level_9.999.png) · [10 GHz](level_10.png) · [10.001 GHz](level_10.001.png) · [All signed differences](levels.csv.gz) · [Distinct channels](unique.csv) · [Counts](summary.csv) · [Depth](depth.csv) · [Cost](timing.csv)

Run `bash PO_REVIEW_11/R6/run.sh` in the review checkout. It builds the smooth offset controls and reuses [R3's fixed polygonal meshes](../R3), [R1's magnetic calculation](../R1) and [Round 9's central GHOST field](../../PO_REVIEW_9/R5). Use `python -B PO_REVIEW_11/R6/check.py && python -B PO_REVIEW_11/R6/refine.py` to check the archives. Codex developed the magnetic-field and quadrilateral electric-field solvers and the comparison outside GRIM. The smooth combined-field reference calls GHOST at [153e3a44](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e). All fields are numerical. The spreads cannot bound absolute physical error.

## Same surface and origin

Use the bare 96 × 8 inch PEC hull, +z toward the nose, phase referenced to the aft plane, VV and HH. Azimuth 0° through 355° by 5° starts on +x and turns toward +y. Elevation is −60°, 0° or +60° from the waterline. Equal smooth azimuths give six distinct responses per frequency. Each signed level error subtracts GHOST CFIE at that frequency. Each signed change subtracts that method's own level at 10 GHz. Subtract the CFIE change to score an error in a change. Phase uses the argument of a complex ratio. Depth measures the drop from the highest smooth elevation in the same polarization. Each smooth azimuth cut has 0 dB depth.

GHOST uses 683 intervals at each frequency. The independent magnetic-field integral equation (MFIE) uses an identical 1,320-node meridian grid across frequency, with modes through ±32. Dropping the central terms from 33 to 36 changes levels by less than 0.000001 dB. The polygonal electric-field grids use 330 intervals × 96 angular cells and all angular indices on 31,680 panels with 63,264 currents. B330 uses integration orders 2/4/6 and H330 uses 3/5/8.

## The repeated weak HH response

At azimuth 0° and +60° elevation HH, parentheses give signed error versus CFIE in dB. The range compares CFIE to the 1,320-node MFIE solve. The last two columns show the polygonal results.

|GHz|CFIE dBsm|Depth / range dB|MFIE dBsm (Δ)|B330 dBsm (Δ)|H330 dBsm (Δ)|
|---|---:|---:|---:|---:|---:|
|9.999|−46.975|64.624 / 0.031|−47.005 (−0.031)|−21.642 (+25.332)|−11.015 (+35.960)|
|10|−47.022|64.672 / 0.027|−46.995 (+0.027)|−21.556 (+25.466)|−14.543 (+32.479)|
|10.001|−47.078|64.728 / 0.120|−47.198 (−0.120)|−21.799 (+25.279)|−18.118 (+28.961)|

H330 changes by +3.528 and −3.575 dB on the lower and upper sides. CFIE changes by +0.047 and −0.056 dB. MFIE changes by −0.010 and −0.203 dB. The smooth calculations differ on the sign of the smaller change. Neither reproduces the multi-dB jump. At −60° VV the lower-frequency H330 change reaches 6.541 dB against −0.377 dB for CFIE.

Of 864 comparisons to the center, H330's change is wrong by over 3 dB on 432, split equally between the 40–50, 50–60 and 60–70 dB depth bands. B330 and MFIE each have zero such misses. The absolute level tells a different story. Both polygonal runs miss all 864 oblique levels over three frequencies and zero of 432 broadside levels. Those 864 misses comprise 432 at 40–50, 216 at 50–60 and 216 at 60–70 dB down. MFIE misses none of the 1,296.

CPU seconds over three frequencies and peak MiB are 35.19 / 1,325 for B330, 92.54 / 1,325 for H330, 211.62 / 1,221 for CFIE and 172.81 / 4,285 for MFIE including the archived central run. Raising integration order on the coarse mesh gains and loses zero absolute-level passes while losing 432 change comparisons.

## Follow-up at 10.001 GHz

[Azimuth, level and phase](phase.png) · [All five meshes](refine_levels.csv.gz) · [Distinct levels](refine.csv) · [Order by order](orders.csv) · [Condition, CPU and memory](refine_cost.csv)

The initial 10.001 GHz MFIE result is close in level on +60° HH yet differs by +8.423° from CFIE. The largest complex difference is the ±4 pair. Its magnitude is 0.165 mm versus 0.062 mm for the sum of all other differences. The condition estimate peaks at that order around 6.91 million. R3's dominant ±9 shift refers to the polygonal solver and a different comparison.

Keep the frequency and ±32 cap fixed. Use the exact same parent panels for the eight-point cases and increase geometric halvings near the corners and tip. The ten-point tests independently change parent panel length to one nominal center wavelength, local Gauss order to 18, near angular order to 13, distant half-circle samples to 68 and drive and receiving samples to 192. The table gives this same +60° HH look.

|Nodes, order, halvings|MFIE dBsm|Signed dB / degrees vs CFIE|Magnitude of ±4 discrepancy, mm|CPU seconds / peak MiB|
|---|---:|---:|---:|---:|
|1,320, 8, 12|−47.198|−0.120 / +8.423|0.165|52.96 / 3,857|
|1,460, 10, 12|−47.170|−0.091 / +6.502|0.126|72.76 / 4,715|
|1,480, 8, 16|−47.088|−0.010 / +0.992|0.016|72.74 / 4,892|
|1,660, 10, 16|−47.064|+0.014 / +0.539|0.008|101.40 / 6,063|
|1,640, 8, 20|−47.061|+0.018 / −0.091|0.006|95.83 / 5,985|

The two most resolved calculations differ by 0.0031 dB and 0.630° here. Across all six responses both are within 0.045 dB and 0.647° of CFIE. On the eight-point path the extra eight halvings cost 42.87 CPU seconds and 2,127 MiB with no change to the 3 dB count. They made the −60° VV level discrepancy slightly worse. The peak condition estimate rose to 31.3 million on the same fourth order while the phase discrepancy fell. The relative linear residual stayed below 4 × 10⁻¹⁵. Neither scalar diagnostic directly measures field accuracy.

The close agreement in level across the two smooth formulations, the isolated change in integration order on the polygon and the weak response's sensitivity to corner refinement point to a numerical origin for the large H330 jumps. Real changes of a few tenths of a dB remain possible on these cuts. This test cannot identify a physical resonance or resolve a finned oblique reference.
