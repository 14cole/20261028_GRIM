# R1 · Verify the streamed whole-vehicle solve

**The streamed calculation reproduced both earlier 10 GHz finned solutions within 0.000000029 dB and cut peak process memory on the larger grid from 6,754 to 1,096 MiB.**

[All levels, differences and phase](levels.csv.gz) · [By depth](depth.csv) · [By cut](cuts.csv) · [Summary](summary.csv) · [Costs and errors](cost.csv) · [Coupling ranks](ranks.csv) · [Topology](geometry.csv) · [Physical root currents](roots.csv)

Run `bash PO_REVIEW_12/R1/run.sh` from the review checkout. For the saved results use `python -B PO_REVIEW_12/R1/check.py`. Codex built the original whole-surface quadrilateral solver, the streamed implementation and the direct check outside GRIM. They share the [Round 9 panel integrals](../../PO_REVIEW_9/R1/AUDIT.md), current basis and drawing. The comparisons isolate numerical reproduction. They provide no new absolute error bound or measurements.

## Three checks

The full vehicle is drawing A, a 96 × 8 inch PEC hull with four swept fins of 76.2 mm span starting at 12° and repeating every quarter turn. Each root spans stations 50.8–203.2 mm on the aft taper. The nose points along +z. Azimuth runs from +x toward +y at 0° through 355° in 5° steps. Elevation is −60°, 0° or +60° from the waterline, VV and HH. The streamed calculation repeats one sector of 108 samples four times. All cases use 96 circumferential cells, graded Gauss orders 2/4/6 and drive order 4 at 10 GHz.

1. [Compact control](compact.png). Replace the cylinder and ogive with a disk closing the 254 mm taper, use two chord and two span intervals per fin, and keep one cell through the root thickness. The [direct solve](oracle.py) deletes the four footprints geometrically and numbers physical edges by endpoint pairs. It assembles the complete 1,152-current matrix on 624 panels and solves all 432 incident states directly. A separate dense solve fills the bare hull. This small control tests the sector and root algebra without compression. It is too coarse for physical interpretation.
2. [20 × 10 replay](replay20.png). Compare 330 meridian intervals, 20 chord and 10 span intervals against [Round 9 C](../../PO_REVIEW_9/R5/full_10_c.npz), with 168 physical root edges.
3. [32 × 16 replay](replay32.png). Compare 527 meridian intervals, 32 chord and 16 span intervals against [Round 9 Dense](../../PO_REVIEW_9/R5/full_10_dense.npz), with 264 root edges. The 32 × 16 fin set also anchors the subsequent geometry checks.

## Method

The [streamed solver](stream.py) assembles successive groups of testing panels and adds each contribution to the corresponding angular matrix on disk. Rows split between groups accumulate into the same flux. For meridian count L the shell blocks have size 2L − 1. Reciprocity gives the negative order from the ordinary transpose of the positive order. This permits storing and factoring just 49 shell blocks for all 96 angular indices. The shell-to-arm interactions retain both signed orders. The four arm sectors share the same solved shell. All filled-patch constraints and the currents at the physical root remain explicit.

For each signed coupling matrix C, signed buckets and pivoted QR select rows B and form C ≈ YB. The solver applies the shell inverse to Y and the uncompressed constraints, then reconstructs the update on the arm currents. Seed 1201 fixes the sequence. The projection expands if the rank is close to its width or ten fresh probe columns yield a relative residual of 5 × 10⁻¹⁰ or larger. The full replays retained 60–131 and 91–173 rows, with maximum probe residual 4.46 × 10⁻¹⁰. These probes cannot bound all possible excitations. Agreement on the actual fields is the stronger check here.

The [geometry check](geometry.py) pairs each noncollapsed physical edge with exactly one neighbor, verifies opposite flux signs and checks the Euler characteristic. It locates each footprint by azimuth and station and checks that each substituted half-edge sits on the correct adjacent panel. For the 32 × 16 set it also builds 641, 756 and 871 meridian grids without solving fields. All 6,528 aft shell cells including 128 covered cells, all 4,352 fin panels, the root trace panels and the signed fin connectivity match exactly. The finer changes occur forward of z = 254 mm.

## Results

The increment is the complex total minus the complex bare field and includes the induced change in hull current. Each dBsm level uses 10 log₁₀(4π |F|²) with F in meters. Signed differences subtract the direct or archived level for the same quantity. Depth is measured below its reference peak at fixed elevation and polarization.

|Grid|Panels / currents|CPU seconds before → after|Peak MiB before → after|Temporary GB|Max absolute dB, total / bare / increment|
|---|---:|---:|---:|---:|---:|
|Compact|624 / 1,152|10.88 → 0.29|127 → 62|0.00062|1.33e−11 / 1.02e−12 / 1.75e−11|
|20 × 10|33,360 / 66,624|49.49 → 25.54|2,139 → 465|1.25|3.41e−9 / 1.70e−12 / 4.62e−9|
|32 × 16|54,816 / 109,536|255.97 → 99.88|6,754 → 1,096|4.44|2.84e−8 / 1.37e−11 / 1.81e−8|

The compact direct calculation evaluates every azimuth independently. After transforming the streamed root currents back to the physical arms and rotating them to all four sectors, the relative Euclidean error across 24 roots and 432 samples was 1.49 × 10⁻¹³ or less. The largest single-sample relative error was 3.55 × 10⁻¹³. Timings are individual runs on a shared host, with the full-size baselines taken from archived runs. The storage change adds temporary disk traffic. Process memory excludes the operating system file cache.

At 15°/+60° HH on 32 × 16 the archived and streamed totals are both −43.117627 dBsm at 20.336 dB down, with signed difference −2.837 × 10⁻⁸ dB. The [five original grids](../../PO_REVIEW_9/R5) span 27.279 dB there. At 60°/+60° VV on 20 × 10 the two totals are −34.983775 dBsm, 11.154 dB down with signed difference −1.743 × 10⁻⁹ dB and 15.022 dB prior spread.

No streamed level differed from its arithmetic control by over 3 dB. Among full-size totals this includes all 788 samples under 10 dB down, 72 from 10 to under 20 and four from 20 to under 30. There is no demonstrated gain or loss in physical accuracy. The large prior spreads still require independent mesh tests.
