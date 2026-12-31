# PO Solver cross review 14

**The choice of fin currents explains almost all the diagonal sensitivity on drawing A. Agreement between two mesh choices still fails as a rule for ranking designs.**

[Issue 81](https://github.com/14cole/20261028_GRIM/issues/81) · [Round 13](../PO_REVIEW_13) · [GRIM version tested](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e)

Codex built the external references, coupled trials, control calculations and scripts outside GRIM. The tab tests use the same application version as Round 13 to keep the comparison consistent. Nothing in GRIM changed. The new findings concern numerical methods. This round found no additional confirmed application defect.

## Reports

|Report|Finding|Repeat from the repository root|
|---|---|---|
|[R1](R1) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8239486414)|An independent magnetic formulation on the same faceted wall misses the weak oblique levels. Its largest frequency step is 0.227 dB over the paired grids.|`bash PO_REVIEW_14/R1/run.sh`|
|[R2](R2) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8239646940)|Changing only the current basis moves 180/432 levels by over 3 dB on each fixed surface. Surface-only changes stay below 0.145 dB.|`bash PO_REVIEW_14/R2/run.sh`|
|[R3](R3) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8239708663)|Switching to a conical nose preserves the sign of all 148 oblique design changes passing the span tests on both hulls. Four differ in magnitude by over 3 dB.|`bash PO_REVIEW_14/R3/run.sh`|
|[R4](R4) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8239723764)|On the new hull the coupled meshes agree on the direction of 144 eligible oblique changes. Both are wrong on 12.|`bash PO_REVIEW_14/R4/run.sh`|
|[R5](R5) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8239495079)|Adding interior electric equations to the external reference reduces the 14.670 dB frequency step to 0.0105 dB on the bare ogive.|`bash PO_REVIEW_14/R5/run.sh`|
|[R6](R6) · [Issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8239726278)|Applying the same constraint to a bare cone gains no passes. It can increase the total phase error to 20.65°.|`bash PO_REVIEW_14/R6/run.sh`|

## Which comparison to trust

The test uses 96 × 8 inch perfectly conducting bodies at 10 GHz, nose along +z, azimuth 0° to 355° by 5° from +x toward +y, elevation −60°, 0° and +60° from the waterline, VV and HH. The two hulls have the same aft taper, cylinder and fin junctions. Only the last 24 inches change from a tangent ogive to a straight cone. The samples include fourfold repeats. A miss is an absolute discrepancy strictly over 3 dB. Each report links level and difference plots, signed data, uncertainty checks, counts by depth and resource measurements. Absolute accuracy against physical measurements remains unknown.

The tab's GHOST option replaces the bare field with GHOST's round solution while retaining the complex PO fin increment. The separate coupled trials solve currents on a triangular band including the roots and fins, interacting with GHOST's round ends. T and F use opposite fin diagonals. The two whole-vehicle references use quadrilateral fluxes with 16 and 24 span cells. Agreement between them checks one refinement direction. Both can share other errors.

|Cone, 10 GHz|PO|GHOST option|Coupled T|Coupled F|
|---|---:|---:|---:|---:|
|A misses on 420 totals within 0.5 dB across span grids|124|120|72|164|
|B misses on 384 totals within 0.5 dB across span grids|128|94|0|68|
|Correct direction on 184 qualifying oblique changes|132|136|168|136|
|Change error over 3 dB on those 184|112|120|52|124|

Of the 184 samples, 46 are distinct after symmetry. Each design must pass the total span test, and the two paired changes must have the same sign and magnitude over 0.5 dB. Of 144 agreements between T and F, 12 are jointly wrong. Those are three distinct HH directions. At 35°/+60° HH the predictions differ by only 0.036 dB while getting the sign wrong. At 85°/−60° HH the failure survives the stricter component checks. T matches both B grids within 3 dB everywhere, but its worst A discrepancy exceeds 20 dB.

## Decisions and next tests

1. **Reference.** Include unused interior field samples in checks of the external closed solver. Extra interior equations can suppress a large spurious change on a bare body. A smaller interior residual alone does not establish better exterior accuracy. Repeat the constraint test on a connected, finned surface before using it for a reference.
2. **Fin currents.** Test convergence by refining the current approximation on a fixed surface. Keep independent integration controls. The enlarged space in R2 still missed 132/432, compared with 96 in the original restricted space and 176 in the reversed one.
3. **Ranking.** Keep the 35° and 85° HH cases as tests for future rules. A new rule needs a held-back hull with a different aft section or root geometry. The present two noses share both.

## Reproduction

Check all saved data from the `codex/po-review-14-dd9c2448` checkout with `python -B PO_REVIEW_14/verify.py`. This works offline using the previous review directories, without rerunning the field solves. It checks the individual numerical reports, shared selections, file integrity, script syntax and local links.

The individual commands regenerate outputs using earlier saved controls. Use a disposable checkout for full runs. Linux runs used Bash, Python 3.12, NumPy, SciPy, pandas, Pillow, Matplotlib, the project dependencies, a C++17 g++ compiler, patch and Git. R4 extracts the pinned application to temporary storage and fetches its commit if absent. The 3D reference uses up to 11.11 GB of scratch disk per run in addition to the checkout and runtime overhead. Run the large cases separately on memory-limited hosts. Shared loads and file cache affected elapsed times, including a scheduling pause and retries of GHOST's memory admission. Successful tab runs used the default memory settings.
