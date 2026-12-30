# PO Solver cross review 13

**Correct the joint distance comparison for repeatability. Keep the 10 GHz design ranking provisional.** The rotation test isolates an implementation error. The 10 GHz comparisons still depend on the reference equation and how the fins are triangulated.

[Issue 81](https://github.com/14cole/20261028_GRIM/issues/81) · [GRIM version tested](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e) · [Previous review](../PO_REVIEW_12)

Codex built the quadrilateral references, coupled trials and independent numerical checks outside GRIM. Several controls use the existing GHOST operators. The application is unchanged. The comparisons have no measured absolute error bound.

## Reports and reproduction

|Report|Finding|Repeat from the repository root|
|---|---|---|
|[R1](R1) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8237988640)|Increasing far integration order changes the ±6 level by at most 0.0083 dB in the last step. A 7.253 dB HH discrepancy remains.|`bash PO_REVIEW_13/R1/run.sh`|
|[R2](R2) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8237968679)|Three smooth ±6 calculations agree within 0.056 dB over 11 frequencies near 10 GHz.|`bash PO_REVIEW_13/R2/run.sh`|
|[R3](R3) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8237806752)|Adding chord cells moves 12 of 432 A levels by over 0.5 dB and none by over 3 dB.|`bash PO_REVIEW_13/R3/run.sh`|
|[R4](R4) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8237940750)|Refining the junction through the fin thickness moves 20 oblique totals by over 0.5 dB. The largest shift is 1.323 dB.|`bash PO_REVIEW_13/R4/run.sh`|
|[R5](R5) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8238056537)|On B the GHOST option cuts misses from 126 to 108 of 396. Both tab methods miss the size of 116 of 188 oblique design changes by over 3 dB.|`bash PO_REVIEW_13/R5/run.sh`|
|[R6](R6) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8237955494)|A squared-distance comparison restores consistent bounce subdivision at four tied vertices and removes a 1.335 dB rotation error.|`bash PO_REVIEW_13/R6/run.sh`|
|[R7](R7) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8238034565)|Direct integration confirms a narrow excursion of the polygonal ±6 contribution at 10 GHz plus 28 kHz.|`bash PO_REVIEW_13/R7/run.sh`|
|[R8](R8) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8238134825)|On B the two coupled meshes miss 76 and 112 of 396. One return moves 16.363 dB when the fin diagonals reverse.|`bash PO_REVIEW_13/R8/run.sh`|
|[R9](R9) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8238107112)|The excursion survives summing all angular orders on the bare polygonal wall. The smooth calculations remain stable.|`bash PO_REVIEW_13/R9/run.sh`|
|[R10](R10) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8238144227)|Enforcing the independent radiated power identity gains zero 3 dB passes for the tested ±6 contributions.|`bash PO_REVIEW_13/R10/run.sh`|

## How to read the comparisons

The 96 × 8 inch perfect conductor points along +z. Sample azimuths from 0° to 355° in 5° increments from +x toward +y, elevations −60°, 0° and +60° from the waterline, VV and HH. The 432 samples include symmetry repeats. For fourfold symmetry there are 108 distinct combinations. For a smooth bare body only six cuts are distinct. Each report gives its reference, signed differences, depths, cut plots, data and costs. A miss means an absolute difference strictly greater than 3 dB before rounding.

A and B share a hull. B has different swept fins and was held back at 10 GHz. The 396 selected B totals agree to within 0.5 dB between two span grids. That test leaves errors shared by both grids unresolved. Of the 188 oblique comparisons selected for ranking, only 12 survive the additional component checks with eight A controls and two B controls. Those 12 represent three distinct cases after symmetry.

The tab's **Solve the round body with GHOST** option adds the complex PO difference between the whole vehicle and bare body to GHOST's bare field. The two external coupled calculations solve for currents on the fins and adjacent skin together with the round ends. T and F reverse the fin diagonals while keeping the same wall diagonals.

## Decisions

- **Confirmed defect.** For the joint test, compare squared distances using the same dot product and keep the square root for lengths. Include quarter turns on B and simultaneous 7° rotation of A and its looks in regression tests. The process-only trial restores symmetry. It shows no consistent gain in 3 dB passes.
- **Reference limitation.** At +60° VV the complete bare Q346 level moves from −33.520 to −18.850 dBsm over 28 kHz. The smooth combined result at the offset is −32.707 dBsm. The offset is a selected stress test. Its 13.857 dB discrepancy cannot be assigned to the finned vehicle.
- **Next tests.** On the same faceted bare wall, compare an independent closed-body formulation at 10 GHz and at the offset. Check convergence of both calculations. On the coupled mesh, hold the physical surface fixed while changing the current basis, then vary the surface interpolation separately. Repeat on a different hull before adopting a ranking rule.

## Verify the saved results

From the review checkout run `python -B PO_REVIEW_13/verify.py`. This checks the saved numerical results and shared counts, local report links, Python and shell syntax, figures and archives offline. It uses the earlier review directories and skips expensive field solves.

The individual commands above repeat each experiment using archived controls from earlier reports. Use a disposable checkout of `codex/po-review-13-c11a4bc1` because the scripts regenerate files. The runs used Linux, Bash, Python 3.12, NumPy, SciPy, pandas, Matplotlib and Pillow. For full solves provide the project dependencies, Git, patch, a C++17 g++ compiler and scratch space for the temporary matrices. Allow more than 11.11 GB of free scratch space for the largest run. Runners that extract the pinned application fetch its commit if missing. Timings depend on shared load.
