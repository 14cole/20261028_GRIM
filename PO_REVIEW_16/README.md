# PO Solver cross review 16

**On the new half-taper hull, PO and the GHOST option choose the same design on all 84 oblique samples that pass the four-control cross check. Both choose the wrong design on 28.**

[Issue 81](https://github.com/14cole/20261028_GRIM/issues/81) · [Previous round](../PO_REVIEW_15) · [Tab revision](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e)

Codex built the full-wave numerical controls and the two-way coupled experiments outside GRIM. All work in this round is confined to this folder. These tests establish numerical sensitivity and transfer to one new aft profile. There are no measurements or absolute error bounds.

## Findings

|Report and issue comment|Result|Repeat a full calculation|
|---|---|---|
|[R1](R1) · [Issue](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8242108984)|On a fixed mesh of the original tapered A, the circulation basis L12 gains 184 passes. Its final current change still exceeds 68% at every look on the primary path.|`bash PO_REVIEW_16/R1/run.sh`|
|[R2](R2) · [Issue](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8242222820)|Independent self and shared-edge integration plus higher quadrature reduces T12 misses from 208 to 176. L12 and G12 keep every verdict at this resolution.|`bash PO_REVIEW_16/R2/run.sh`|
|[R3](R3) · [Issue](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8242369878)|The middle hull reverses five of 15 distinct eligible oblique rankings shared by both endpoint hulls. All five survive the interior fit.|`bash PO_REVIEW_16/R3/run.sh`|
|[R4](R4) · [Issue](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8242375105)|The unchanged tab gives 280 misses with PO and 300 with the GHOST option across both vehicles. The net effect changes sign under an alternative reference.|`bash PO_REVIEW_16/R4/run.sh`|
|[R5](R5) · [Issue](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8242461930)|On the half taper T12 and G12 get all 296 eligible signs right. Against ordinary F871, T12 has zero eligible change errors over 3 dB and G12 has four.|`bash PO_REVIEW_16/R5/run.sh`|
|[R6](R6) · [Issue](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8242384853)|One symmetric pattern explains the largest integration sensitivity. At 65°/−60° HH three T levels agree within 0.476 dB and T12 still misses by +6.394 dB.|`bash PO_REVIEW_16/R6/run.sh`|

## Which comparison to trust

All tests use closed 96 × 8 inch PEC ogives with four swept fins at 10 GHz, nose along +z. Azimuth runs from +x toward +y over 0° to 355° by 5°. Elevations are −60°, 0° and +60° from the waterline. Each drawing has 432 VV and HH samples including weak returns. Each symmetric reference repeats 108 distinct combinations. The reported difference is trial minus control and design change is B minus A. Depth is below the peak for a given elevation and polarization. A miss requires a magnitude strictly over 3 dB.

The new hull closes at five sixths of the body radius, halfway between earlier profiles. Changing slope moves the roots and tips. B changes fin span, sweep, tangential position, thickness and orientation together. Comparisons concern those two complete drawings.

* **PO and the GHOST option** use the unchanged tab. The option subtracts bare PO from the complex vehicle field and adds the round-body GHOST result. It retains the PO fin increment.
* **The coupled solver** joins GHOST's round ends to a triangular band with the fin roots. Currents on the band can excite both ends and return to any fin. T, L and G change the allowed internal currents within each fin patch. The number after a letter counts independent span groups on a fixed physical surface. The c suffix splits the middle first.
* **The reference** solves wall and fin currents together on connected quadrilaterals. F871 has 16 span cells and S24 has 24. Each has a second solution fitting interior equations at weight one. An eligible comparison needs both ordinary levels to move by at most 0.5 dB and both design changes to clear 0.5 dB in the same direction. The [four-control cross check](R5/design.md) adds the fitted pair, all 16 cross combinations and component and complex stability tests.

|Half taper at 10 GHz|Level misses A / 432|Level misses B / 432|Right eligible oblique signs / 200|Oblique change errors over 3 dB / 200|Right oblique signs on cross check / 84|
|---|---:|---:|---:|---:|---:|
|PO|132|148|132|108|56|
|GHOST option|164|136|132|112|56|
|Coupled T12|16|12|200|0|84|
|Coupled L12|64|20|192|44|84|
|Coupled G12|20|4|200|4|84|

The table uses F871. A further 96 broadside comparisons qualify. The three coupled spaces get all their signs right and each tab choice gets 92 right. The 296 eligible samples amount to 74 distinct comparisons. Across all 288 oblique samples without a qualification screen, T12 and G12 get 276 and 272 signs right, respectively.

At **70°/+60° VV**, F871 gives A −24.651 dBsm at its peak and B −30.746 dBsm, 9.326 dB down. All 16 control pairings put B between 5.871 and 6.265 dB lower. PO and the GHOST option put it 2.509 and 2.530 dB higher. T12 gives −5.839 dB and G12 gives −8.388 dB.

![Design change and signed differences at every sampled azimuth](R5/paired.png)

## Decisions

1. Solve the actual aft profile for both designs. Endpoint agreement and the common PO fin increment can each preserve the wrong order. Keep 25°/+60° VV, 70°/+60° VV and 70°/0° VV as comparisons on the new hull.
2. Keep the ordinary and interior-constrained controls separate. Fitting reduces median span-induced root changes from 9.40% to 3.89% on A and 8.29% to 3.75% on B. Compared with a fixed plain 24-cell reference, fitting the 16-cell result gains four passes and loses 20 across the two drawings.
3. Keep T12 and G12 paired for an independent integration and frequency check on both half-taper drawings. Against F871 G12 gains 16 level passes and loses 12 relative to T12. Against S24 it misses 16 levels and T12 misses eight. On the same 296 comparisons T12 has zero change errors over 3 dB on either ordinary grid but eight and four against the fitted grids. This evidence does not support switching the basis in general.
4. Use the [symmetric current pattern](R6/pattern.png) to test the cause of the T8 instability. Repeat at neighboring frequencies, compare interior fields and resolve the dominant sector independently. A single fit accounts for the complex integration shift, but it uses currents from both runs. The data provide no basis for removing a mode. The tests identify limitations of the external trial and the tab comparison, with no new confirmed GRIM defect.

## Verification

Run `python -B PO_REVIEW_16/verify.py` from `codex/po-review-16-acf32223` to audit the saved results. The checks use earlier review folders and run without an installed GRIM. They cover numerical replay, control and selection agreement between reports, local links, archives, plot files and syntax.

The full commands write their own data and plots. Use a disposable checkout. The Linux setup used Python 3.12, NumPy, SciPy, pandas, Matplotlib, Pillow, the tab dependencies, Git, Bash, patch and g++ with C++17. The coupled runs use earlier review kernels at 74a63159. R4 extracts the pinned application revision into temporary storage. Missing pinned commits can be fetched by the scripts. R6 uses the stored R2 local integrals. For end-to-end regeneration run in numerical order. Run commands separately on memory-limited hosts. R3 uses up to 11.11 GB of scratch beyond the checkout. Timings are from a shared machine. Two B option attempts hit the live memory gate before an unchanged call succeeded with more free memory.
