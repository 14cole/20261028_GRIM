# Half-taper transfer test

[Two-way coupled method and checks](../R1/method.md) · [Whole-vehicle references](../R3) · [Tab runs](../R4)

## A choice made on different hulls

Round 15 found that the 12-interval circulation space L did well on tapered A and lost its advantage on the cylinder. The space G with two charge slopes per patch got 236 of 240 qualifying oblique design signs right on the cylinder. For this new test keep G12 as the candidate, T12 as the incumbent diagonal basis and L12 as a separate comparison. Retain all three regardless of how well a coarser result scores. The half-taper hull had no role in choosing these spaces. The two fin drawings share one new hull, so their errors may have common causes.

The geometry stays fixed for all 21 spaces per vehicle. The coupled solutions use no total fields or currents from the other solvers. The triangle generator shares the new taper definition with the tab study and the independent root checks reconstruct the drawing from dimensions. Each solver has a separate mesh. This checks transfer across hulls at fixed frequency. It leaves open the sensitivity of the new hull to integration beyond the rule used here.

## Scalar levels

Use the [R1 definitions](../R1/method.md). The first comparison is with F871. Also compare with S24, and weight-one interior fits at both span grids. Preserve every sampled return including broadside and weak looks. In [gains](gains.csv) a gain is a pass replacing a miss against F871. A loss is the reverse. The four-control selection for single designs uses at most 0.5 dB full range for that design. The distinct paired selections below use both designs.

## Comparing designs

For each azimuth, elevation and polarization take the level on B minus the level on A. Positive means B returns more. A right sign requires a strictly positive product with the signed F871 change. A prediction of zero fails this test. The signed error is the predicted change minus the F871 change. Count discrepancies strictly above 3 dB in absolute value. The two levels can individually pass with the order reversed. The change can pass while one or both levels miss. Depth of a paired sample is measured below the B reference peak of the same elevation and polarization. The A depth is also stored.

For each look the [paired file](paired.csv.gz) includes all controls and tab changes, both trial levels and their root errors, and the exact selection flags used in R3 and R4. Assertions check those sources separately. Use the flags as follows.

|Selection|Requirement|
|---|---|
|all|All 432 samples including tiny changes. Descriptive only.|
|eligible|Both ordinary levels move at most 0.5 dB under span refinement. The two B minus A changes have matching signs and magnitudes above 0.5 dB.|
|cross|Also require separate stability of bare, incremental and total returns in level and complex amplitude and a common sign beyond ±0.5 dB for all four combinations of ordinary A and B levels.|
|four_eligible|Require eligibility separately on plain and fitted pairs with the same sign.|
|four_stable|Additionally limit each design's four-level range to 0.5 dB.|
|four_cross|Require four_eligible and cross and the same sign beyond ±0.5 dB on all 16 combinations of A and B levels.|

The complex test in cross uses a relative change at most 1 − 10^(−0.5/20). The last two selections can retain different directions. Qualification uses only the external controls. In [rank counts](rank.csv), wins and losses count sign improvements and regressions compared with the named baseline. Gain and loss count changes in the 3 dB verdict on the predicted difference. Over3 counts failures against F871. Pass_wrong counts wrong signs despite two passing absolute levels.

## Could a user recognize a reliable comparison in advance?

The [screens](filters.csv) use only the trial results to select a prediction, then evaluate it on the qualifying references. Apply them to either final three results (8, 10, 12) or the union of both paths (8, 8c, 10, 10c, 12). The c suffix splits the middle first. The endpoints are shared.

* **common_sign** requires every predicted B minus A to agree in sign with magnitude over 0.5 dB.
* **change_close** adds a range of at most 0.5 dB across those predicted changes.
* **both_close** adds to common_sign the separate 0.5 dB range test on each design's levels.
* **joint_close** adds to both_close the 10% root-current change test on each final step and both vehicles.

The screens report accepted, incorrect, and discarded correct and incorrect predictions. There is no accuracy claim for a screen accepting zero samples. No screen uses the reference to change the reported trial field.
