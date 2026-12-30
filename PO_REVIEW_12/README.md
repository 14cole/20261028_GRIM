# PO Solver cross review 12 · The full vehicle at 10 GHz

**Only 24 of 288 oblique samples agree within 0.5 dB in all three fields across six calculations, and every one is at −60° HH.** Those samples represent six distinct directions. No gain for the tab's GHOST option on that subset survives the choice of reference. The comparison cannot yet support an oblique solver ranking on a second drawing.

[Final comparison](R8) · [Tab levels and signed differences](R8/tab.png) · [Fin contribution](R8/increment.png) · [Each look](R8/levels.csv.gz) · [Coverage](R8/coverage.csv) · [All issue reports](https://github.com/14cole/20261028_GRIM/issues/81)

## What changed

Following [Round 11](../PO_REVIEW_11), Codex built a disk-backed whole-surface electric-field calculation outside GRIM for the complete 96 × 8 inch four-fin PEC drawing A. It solves 96 angular cells by Fourier order and joins the four fin sectors at their physical roots. It uses no GHOST end operators. The larger replay reproduced the earlier whole field within 0.000000029 dB. Its process peak fell from 6,754 to 1,096 MiB and CPU time from 255.97 to 99.88 seconds, using 4.44 GB of temporary disk. The largest run by current count in this review solved 182,112 currents. The highest process peak on the new full-size controls was 1,870 MiB plus 11.11 GB of scratch space. Filesystem cache is additional.

The new calculations preserve all 264 physical root edges and signed traces. The **current coefficients are solved again** on every grid. The forward refinement holds the entire aft mesh and every fin panel fixed. It changes the number of meridian intervals from 527 to 641, 756 and 871. The same wall operator gives the complex bare response and the total with all four fins attached. Their complex difference includes the induced change on the wall. Standalone bare assembly reproduces each corresponding field and its paired angular contributions within 10⁻¹² m. That check separates implementation agreement from the question of physical accuracy.

Azimuth runs from +x toward +y in 5° steps from 0° through 355°. Elevation from the waterline is −60°, 0° or +60°, with the nose at +z. Each grid includes VV and HH. The 432 samples include 108 distinct combinations under fourfold symmetry. All 144 broadside samples satisfy every screen below. The oblique rows contain 72 distinct combinations repeated four times.

|Reference test on the oblique samples|Total levels within 0.5 dB|Total, bare and increment each within 0.5 dB|All three complex amplitudes within 5.59% of F871|
|---|---:|---:|---:|
|F641, F756, F871|260 / 288|168 / 288|104 / 288|
|Also aft refinement, higher integration orders and finer span|152 / 288|24 / 288|16 / 288|

The two last columns use different tests. Twelve oblique samples pass both on the six controls. The range test uses maximum minus minimum. The complex test uses the magnitude of the complex change divided by the F871 magnitude. Its exact cutoff is 1 − 10⁻⁰·⁰²⁵. Neither test bounds common bias. No measured data are used in this round.

## What can be compared

The tab option **Solve the round body with GHOST** changes only the complex bare term. The separate triangular trials solve for coupled currents in a band of triangles connected to GHOST ends. Codex built those trials outside GRIM. Changing the fin diagonals materially changes the result.

Using F871 as a numerical comparison point and counting absolute differences strictly above 3 dB, the tab option reduced misses from 124 to 100 on the 404 samples passing the original total test. On the 296 samples passing the six-control total test it reduced misses from 76 to 56, gaining 32 and losing 12. That subset keeps only four of 60 samples 10–20 dB below the cut peak. On all 60, PO misses 28 and the option misses 40. The remaining 372 are less than 10 dB down. PO misses 120 there and the option misses 88.

At 75°/−60° HH the tab option is −25.794 dBsm against F871's −22.973 dBsm, 1.616 dB down. The signed difference of −2.821 dB becomes −3.068 dB against H871. This one direction, repeated four times, accounts for the only apparent gain where the three field levels separately agree. On the same 24 samples the shared tab increment misses against all six controls 16 times.

## Reports and reproduction

|Report|Question or finding|Repeat from the review checkout|
|---|---|---|
|[R1](R1) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236567256)|Disk-backed whole-vehicle solver. Replay of two full 10 GHz grids and a direct compact check.|`bash PO_REVIEW_12/R1/run.sh`|
|[R2](R2) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236643345)|Four fixed-root meridian meshes. The bare and induced changes can oppose each other.|`bash PO_REVIEW_12/R2/run.sh`|
|[R3](R3) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236728593)|Bare closure using an independent assembly and three smooth controls. Separating cylinder, ogive and aft effects.|`bash PO_REVIEW_12/R3/run.sh`|
|[R4](R4) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236670538)|Original three-mesh comparison with the tab and four coupled triangular solutions.|`bash PO_REVIEW_12/R4/run.sh`|
|[R5](R5) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236677557)|Aft disk and taper refinement with the junction and its neighbors held fixed.|`bash PO_REVIEW_12/R5/run.sh`|
|[R6](R6) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236800391)|Integration order at fixed geometry. A 14.137 dB increment change accompanies a 1.036 dB total change.|`bash PO_REVIEW_12/R6/run.sh`|
|[R7](R7) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236755576)|Span subdivision on the same bilinear surface. The bare field stays identical.|`bash PO_REVIEW_12/R7/run.sh`|
|[R8](R8) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236869259)|Final comparison of PO, the GHOST option and four coupled trials on six controls.|`bash PO_REVIEW_12/R8/run.sh`|
|[R9](R9) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236879925)|Isolated far, near and singular integration changes on the bare hull.|`bash PO_REVIEW_12/R9/run.sh`|

Run `python -B PO_REVIEW_12/verify.py` to check all saved fields, 39 plots, numerical tables, report links and summary counts offline. The scripts use Bash, Python 3.12, NumPy, SciPy, pandas, Pillow, Matplotlib and a C++17 compiler on Linux. The runners reuse published inputs from this branch and build the external C++ kernel in temporary space when needed. R4 and R8 score the saved fields. The reported times are single-worker runs under shared load. For regenerating dependent reports after changing numerical inputs, run the scripts in order. Set `TMPDIR` to a filesystem with room for the largest temporary file set.

## Decision and next test

The main limitation is the external numerical reference. A higher matrix integration order makes a weak bare return worse by several dB against three smooth calculations. Changing the order for distant panel pairs alone accounts for most of that shift. The largest oblique change in the bare field is associated with angular orders ±6. The evidence establishes neither an interior resonance nor a GRIM code defect.

First check the convergence of order 6 on the bare wall using successively higher far orders and an independently integrated block. Repeat on neighboring frequencies to separate a narrow conditioning problem from a persistent mesh error. Once stable, repeat the whole vehicle with independent changes to the root chord spacing and the single cell through the thickness. Test any proposed remedy on another drawing before comparing designs. No production change is justified here.

The application comparison uses [153e3a44](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e). All additions are confined to `PO_REVIEW_12/` on `codex/po-review-12-d737b0e8`, based on [Round 11](https://github.com/14cole/20261028_GRIM/tree/d737b0e82bbcd2c051d0bdb5c47fcbb1b56dddd4). GRIM and the submission branches are unchanged.
