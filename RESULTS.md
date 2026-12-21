# Blind detection and accuracy findings

[Analysis plan](PLAN.md) · [Second test plan](extension/PLAN.md) · [29-case scorecard](audit.csv) · [Reproduction](REPRODUCE.md)

## Original fits

Linux x86-64. Seventeen of 29 requests passed every numerical comparison. All 29 passed the solver's existing quality gate. All rows of each compressed operator were compared with coefficients freshly evaluated by the native oracle in the same permuted order. Every operator passed the 1e−11 physical and dimensionless row metrics on **all** rows. Neither extra check triggered on these 29 operators. The count of natural operator failures in these panels is zero, so neither panel establishes a sensitivity to natural defects.

Each request used both polarizations at 361 azimuths (0–360° inclusive), for 20,938 returned columns. Counts include the repeated endpoint and the same cylinder at three refinements.

| Original fit | Requests | Physical misses | Equilibrated misses | Field misses | Requests passing all |
|---|---:|---:|---:|---:|---:|
| First panel | 21 | 186 | 3,719 | 831 | 12 |
| Additional panel | 8 | 0 | 1,444 | 694 | 5 |
| Total | 29 | 186 | 5,163 | 1,525 | 17 |

The three miss counts overlap. A column passes at physical and equilibrated backward errors up to 1e−12 each and complex field difference up to 1e−10 relative to the channel peak on an identical mesh. All dense references passed their backward checks. Their worst physical and equilibrated errors were 2.54e−15 and 2.87e−16. Each compressed audit used identical RHS arrays, checked bytewise. These are comparisons on a discretized system. The native coefficient oracle shares kernels with the solver.

[The skewed core](raw/skew2-stock.json), relative permittivity 400, reached 1.04e−8 peak-relative field difference with a condition estimate of approximately 8.3e5. The [lobed body](raw/lobes0-stock.json) had 186 physical misses at an estimate of about 1.1e4. The worst equilibrated error in either panel reached 1.74e−10. The contribution from the operator difference alone crossed the equilibrated limit on 5,159 columns. The retained-system term alone crossed it on 653. The decomposition uses b−Ax = (b−Hx) + (H−A)x. The counts are neither additive nor a causal attribution on every column.

Worst magnitude and phase differences in the two unperturbed panels were 6.68e−7 dB and 4.10e−6 degrees rounded up. **No field below −80 dB was exercised**. The proposed 1e−5 dB and degree policy remains unqualified. Meeting these targets here does not waive the residual or field tests.

## Blind placements

The [first panel](raw/placements.json) includes the original eight-row check. The [follow-up](extension/placements.json) adds the column screen and second panel. There are 118,784 offline placements from 29 operators × four mask families × 1,024 trials. These reuse fitted blocks and sampled positions. They are neither independent solver runs nor an estimate of real failure frequency.

For each placement, select one polarization and uniform random fitted lists. Scale one row or an interval of a list by 1+2e−6. Wrap intervals at the list end. For two lists, use eight rows per list. All selected list rows were above the operator threshold under this fixed-scale perturbation model. Rows already failing calibration or a normal holdout are excluded from the following table. Uniform is the expected number of hits for eight random fresh rows, computed without replacement. Both detectors are evaluated against the same escaped masks.

| Panel and damage | Escaped | Outside selected leaf | Eight rows hit | Uniform expectation | Column indications |
|---|---:|---:|---:|---:|---:|
| Original, one row | 19,556 | 16,406 | 178 | 128.3 | 17,294 |
| Original, eight | 10,008 | 8,597 | 586 | 506.7 | 9,468 |
| Original, 48 | 162 | 162 | 0 | 41.4 | 150 |
| Original, two lists | 4,794 | 3,376 | 627 | 466.5 | 4,742 |
| New, one row | 7,481 | 6,078 | 69 | 47.8 | 7,211 |
| New, eight | 4,036 | 3,284 | 327 | 201.9 | 3,957 |
| New, 48 | 70 | 54 | 16 | 18.1 | 70 |
| New, two lists | 1,924 | 1,242 | 278 | 187.7 | 1,921 |

**Interpretation.** The eight-row rule picks the leaf containing the largest calibration error before examining a fresh validation draw. When a defect is independent of calibration, the chosen region often has no damaged rows. The 99.06% calculation on one known matrix required selection of the correct leaf.

The second rule samples eight stratified **columns**. It estimates row sums by multiplying contributions by stratum widths. Only the eight largest new candidate rows above the existing limit qualify for full-row confirmation. The fixed screen costs 8N coefficient positions per paired request. Confirmations cost up to a further 8N. Scores alone cannot authorize rejection or replacement. The first panel was used to motivate this alternative. The second panel was defined before its evaluation.

Column indications in the table count a damaged row with a projected score over the limit, before repair, in an offline replay. No clean fresh row scored above the limit. For two lists the statistic is the union of individual positive signals. It does not model exact combined sums or guarantee that both lists will be attributed. The lists were perturbed with fixed normalization, holding the fitted operators fixed. The full solves below inject before establishing checksums and recompute norms.

## Actual end-to-end challenges

The injection harness deliberately chose **favorable** and **hostile** placements using the unaltered control data. These tests exercise implementation paths. They are separate from the randomized coverage experiment.

* Displaced low-rank list error outside the top leaf and both original samples. The eight-row approach missed it in seven of seven full solves. Every one of their 5,054 fields exceeded 1e−10. The column approach was run on six matching examples and triggered repair in all six. Three cleared every numerical target. The other three already missed targets on the original fit.
* [Single unseen near entry](extension/solves/lobes0-columns-needle.json). Both deliberate tests missed the single modified coefficient. In one case the VV field error reached 7.52e−5 and the product gate passed. Neither sampling strategy can certify arbitrary coefficient integrity. This is a constructed fault before worker checksums. It says nothing about actual hardware fault rates.
* Multiple damaged lists. The ordinary-sample conflict declined repair and fell back to tiles. Two hidden-list challenges with each detector also ended in tiled recovery, with no field misses. Six isolated denial tests covered cap, storage refusal, interrupt, damaged draft checksum, failed recheck and conflicting lists. The layout, original ledger and integrity checks survived each denial. Those six harnesses intercepted the exception before normal routing.
* **22 committed repairs**, including repeated cases and channels, all cleared the 1e−11 operator checks on full censuses. Nine passed every dense comparison. Thirteen had numerical misses, all on inputs already missing at least one target. On [pinch1](raw/pinch1-repair-local-ok.json) the VV field miss count rose from 307 to 313. On [skew2](extension/solves/skew2-columns-away.json) the worst field difference rose from 1.04e−8 to 1.60e−8. Improving an individual block can change cancellation of approximation errors.
* A deliberately induced failure on the two-body case was repaired accurately. The lobed test still missed 28 fields after local repair. Its tiled fallback passed every dense comparison. This distinction rules out a blanket replacement of fallback with local repair.

## Physical cross-check

Concentric dielectric control at 0.87 GHz, radii 0.10 and 0.045 m, shell relative permittivity 3.4−0.08i, core 17. Independent cylindrical-wave series with 32 and 48 terms agreeing to 1e−13. Worst relative complex field error after row-triggered paired replacement follows the mesh.

| Sides per interface | VV | HH |
|---|---:|---:|
| 288 | 3.388e−4 | 6.220e−4 |
| 416 | 1.625e−4 | 2.988e−4 |
| 576 | 8.481e−5 | 1.561e−4 |

Doubling resolution reduced the physical discrepancy roughly fourfold. The dense, original compressed and repaired errors on each mesh agree within 6e−12. The fine mesh still missed the equilibrated target in 408 columns after repair. The series check covers this geometry only. There was no independent field solution for the asymmetric bodies, no new energy or reciprocity qualification, no deep-null test, and no native Windows or macOS run in this research.
