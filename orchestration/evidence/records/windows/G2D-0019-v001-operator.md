# G2D-0019 v1 · Native Windows diagnosis of the 8 GHz operator rejection

**C has 49 offending rows in one 178-row leaf.** On the fixed Windows operator the existing joint sample has a 49/178 or 27.53% chance to hit this set. The fixed calibration missed it. Checking either polarization can reject the entire pair. [Two seeds for every position, with native decision results](G2D-0019-v001-holdout-witnesses.csv) · [Original refusal](G2D-0019-v001-rejection.md) · [Windows admission](G2D-0019-v001-admission.md).

Same native machine, input and budget as the linked traces. 21 December 2026 UTC. Fresh isolated exports at A `6a1e8a5af4982c1942a7472cff0f82a1ed533bf7`, B `8b7f11c267c0ea1b7b5ba757f4e645ae466cac84` and C `9031e3af37857db4cd78c330b57722d0f03885a4`. Stock airfoil in inches, P1 at 8 GHz, 22,794 unknowns, four threads, automatic, 12 GiB, shipped fit and validation code. The reference limit in this note is the **operator** limit of 1e−11. Physical and row-equilibrated solution errors are separate tests.

## What failed

Original DOF numbers below are zero based. The complete B and C operator audits gave bit-identical scaled errors, row differences, norms, tails and both physical bounds in original DOF order for both polarizations. The counts and maxima below apply to each.

| Channel | Scaled above limit | Physical above limit | Peak scaled / DOF |
| --- | ---: | ---: | --- |
| VV | 28 | 17 | 2.28961e−11 / 10009 |
| HH | 49 | 29 | 3.84242e−11 / 10046 |

- VV scaled violations span 10007–10013, 10039, 10041–10049, 16953–16954 and 16983–16991.
- HH scaled violations span 10007–10013, 10032, 10039–10051, 10055–10059, 10061–10063, 16952–16955, 16983–16992, 16998–17000 and 17005–17007.
- All physical violations also fail the scaled check. The VV set is contained in HH. Leaf 69 of 128 in tree order covers positions [12287, 12465). Its calibration midpoint maps to DOF 16994. A had zero violations of either operator bound on either polarization. Its peak scaled error was 3.736e−12.

## Independent check

1. After calibration in a fresh unmodified C solve, compare all 519,566,436 coefficients per polarization from the fitted H matrix with fresh direct paired queries in 30-row strips. Use the release row sums, tail bounds and frozen compression scales. Bound the physical denominator with the fitted norm and the maximum including every exact row. Both endpoints give the same classification. The extra queries use separate counters. They take 98.11 s on C and are excluded from all clean timings.
2. The continuous strips and the production scattered samples gave slightly different floating-point results. At 10051 HH the strip gives 1.53780100e−11, the actual captured holdout gives 1.53854709e−11. To test sensitivity, run the [original sampler and validator](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/compressed/hmatrix.py) on private sample buffers over the same immutable fitted blocks. Start with 1108550776434041670, then scan seeds from zero, keeping the first two hitting each member of this leaf. Each call samples all 128 leaves with the original RNG. Both polarizations receive the same row IDs. Verify the original samples, scales and block integrity on return. This is stratified coverage of the implicated leaf.
3. Both panels independently returned 28 VV, 49 HH and 49 joint rejections. All 712 channel classifications agreed with the strip prediction. No other leaf supplied a failed row. The CSV gives the maximum across each 128-row sample per polarization, the selected original and tree indices, both integer seeds and the two pass flags. Read seeds as integers or text. The 19-digit seed cannot be stored exactly in an ordinary spreadsheet number.
4. The first observer stopped on the timing decorator while reading a rejection traceback. The corrected observer identifies the real validation frame by source, method and instance. The complete panel took 325.22 s. After the external study returned, the original fresh holdout independently rejected the pair, then the original recovery refused. No parameter or gate changed. The completed sample evidence was preserved before that exit.

The conditional probability follows from uniform selection of one row in each leaf on this frozen operator. The deliberately selected seeds test classification. This probability cannot be generalized to other workloads. The two panels tested 19,720 distinct DOFs across all companion draws. An independent full scan covered every DOF. Preserve the gates and investigate how the paired fit can pass the original check more reliably. Changing which rows are tested would leave the operator discrepancy unresolved.

Native panel JSONL SHA-256 `e837c2ace1329d0942760b0fe967e2183bdd73edbfd8ed336cfea436afa950b7`. Control record SHA-256 `5327cebfcd1f045f033fc6b9437082ed9f64321ea797e13f180443aea3647be4`. Raw operands and traces stay local.
