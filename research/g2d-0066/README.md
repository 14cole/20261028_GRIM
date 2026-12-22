# GHOST 2D · What actually lowers peak RAM

**G2D-0066 • Cloud research • 22 December 2026**

**Keep the paired solver as the normal path.** Processing one polarization at a time freed almost exactly one operator, but the solver had to evaluate nearly twice as many coefficients. Smaller batches saved less memory while keeping the shared kernel work. Test the choice between those two existing paths under pressure before adding any new production logic.

[Reproduce](REPRODUCE.md) · [Dense checks](results/accuracy.csv) · [Timings](results/timing.csv) · [Per-case changes](results/percent.csv) · [Larger runs](results/scale.csv) · [Separate Windows review of 0062](WINDOWS-REVIEW.md)

## Where the gains came from

All comparisons below use the [frozen 0063 research implementation](https://github.com/14cole/20261028_GRIM/tree/53fc0fd3f09dfef2336a00cf64a771f64c072363/research/g2d-0063), including its accuracy changes. The original [main](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST) supplies the dense references. Nothing here is a delivered gain on main.

| Change from 0063 | Median peak RSS | Median wall time | Median coefficient requests | Cases with lower RSS |
|---|---:|---:|---:|---:|
| Separate polarizations | −15.1% | +32.1% | +99.4% | 11/12 |
| 128 angles per batch instead of 256 | −9.4% | +12.8% | Unchanged | 12/12 |
| Separate plus 128 | −24.5% | +45.9% | +99.4% | 12/12 |
| Reuse private QR workspace at 256 | −0.9% | +5.2% | Unchanged | 8/12 |

The table uses the median of twelve per-case changes. Each case has two fresh executions per arm in reversed order, 120 processes total. Timing noise was substantial. On a shared four-core Linux allocation, CPU contention varied between runs. The measured time changes do not establish a precise penalty or any speedup. The unchanged operator assembly in the QR arm alone moved +3.7% at the median. The deterministic work counts and repeated peaks carry more weight.

[Supplemental paired CPU measurements](results/cpu.csv) cover a PEC notch and nested insert, 20 more runs. Separate assembly increased CPU time by 19% and 34%. Half batches changed it by −2.4% and +0.7%. In the main 12 cases smaller batches increased columns actually solved by a median 15.9%, up to 137.5%. A smaller batch can lose angular reuse. These measurements do not justify changing the normal width.

## The major memory cost is overlap

[Stage observations](results/lifetime.csv) on four cases first recorded the high-water mark at a solve entry while the partner matrix was still held. On the ten paired timing cases the median of saved peak MiB divided by second-operator MiB was **0.982**. The two sheet plus body controls already had separate paths and saved essentially nothing from requesting separation. [Overlap table](results/overlap.csv)

| Single Automatic run | Unknowns | Paired MiB | Separate MiB | Peak change | Coefficient requests |
|---|---:|---:|---:|---:|---:|
| Asymmetric dielectric | 13,120 | 1,104 | 848 | −23.1% | 10.73M → 21.29M |
| Nested insert | 12,654 | 1,410 | 1,023 | −27.4% | 18.45M → 36.79M |

On the insert, cumulative retained storage stayed near 786 MiB across both polarizations. Their lifetimes changed. Paired and separate field errors against the previously audited two-process dense reference were 1.02e−11 and 9.08e−12. On the asymmetric dielectric the two compressed answers agreed to 1.41e−12 of peak. No large dense reference was available there. Large runs used all 361 azimuths and two channels. They do not constitute all-row residual audits at scale. The six single-run times in the scale table varied with host load.

The [QR change](LEAN-DIFF.md) reuses the private normalized RHS, avoids a second proposal difference buffer and removes empty matrix products. On a controlled 4,096-row problem it reduced peak traced QR allocations from 64.7 to 50.6 MiB. Full-process RSS changed by −22 and +1 MiB on the two larger cases. The reduction is too small and inconsistent for a separate product change. [Ownership and restart tests](results/probe.csv) preserved all 14 event traces. Two synthetic raw digests differed only in the sign of floating zero. All 14 normalized digests agreed. MemoryError and cancellation propagated.

## Accuracy and recovery

- 28 geometry and material cases, 768–4,172 unknowns. The 16-case panel covers PEC, impedance, sheets, dielectric and magnetic media, coatings, nested and separate bodies, and sheet plus solid. Twelve transfer checks include asymmetric shapes, gaps, P2, P3, lossy media and permittivity ratios up to 400. Related cylinder meshes are not independent geometries. One small case used tiles. All thresholds were preserved.
- 140 same-mesh comparisons, **101,080 delivered column checks** including the reference research arm. No physical or equilibrated backward error exceeded 1e−12. No field error exceeded 1e−10 of channel peak. Worst values were 6.93e−14, 6.60e−13 and 7.08e−11. The QR arm replicated all 28 sets of fields and solution blocks byte for byte. All timed repeats agreed with their corresponding audited field digests.
- The initial dense hash guard stopped on magnet and loose at width 128. Repeating with a matching dense batch width preserved every assertion. The two dense references differed by 6.40e−15 and 1.19e−15 of peak. [Matched-width procedure](recheck.py)
- [Analytic cylinder](results/series.csv) error dropped about fourfold for each panel doubling from 192 to 768 for all five arms and dense LU. At 768 sides the physical error was about 7.42e−5 VV and 8.45e−5 HH. Same-mesh agreement is a separate and much smaller quantity.
- On the QR implementation, [eight bistatic checks](results/physics.csv) agreed with dense fields within 5.58e−13. Reciprocity defects changed by at most 1.18e−13 and scattering-to-extinction extrema by 9.65e−14. They were compared with dense results for the same materials, without assuming lossless behavior. [Four null fixtures](results/nulls.csv) covered 603 samples below −80 dB, worst absolute discrepancy 6.43e−14 of peak. These are regression checks. The proposed magnitude and phase targets remain diagnostic only.
- [188 tests passed](results/tests.txt) on the QR overlay. [All 14 controlled recovery checks](results/recovery.csv) met the expected outcomes, including failed admission, invalid residuals, cancellation, corruption, retry failure with chained cause, and clean dense or tiled recovery. Successful fault runs used field comparisons. No real out-of-memory kill or filesystem exhaustion was induced.

## Decision and next experiment

The existing [planner](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/compressed/runtime.py#L113-L139) already prices a separate path if the paired one cannot be funded. [Angle-width recovery](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/execution/angle_batch.py) also exists. There is no reason to add user options.

[116 dry prices](results/quotes.csv) across 29 hierarchical meshes show why both alternatives matter. On the small insert, paired 128 was priced at 332 MiB versus 338 MiB for separate 256. On the large insert the order reversed at 1,564 versus 1,508 MiB. These are first-mesh phase prices before live adjustments. They exclude no required production checks and were never returned to the solver.

Next, compare the cheapest **admissible** paired width with separate full-width execution under actual constrained allocations. Test above and below the transition, include process commit, per-worker aggregate peaks, batch retries and completion time. Keep storage, live-memory and integrity checks. Validate on a quiet native Windows system before changing selection. A longer-term design should retain shared coefficient evaluation while limiting the inactive partner's residency. Simple separation measures the potential memory saving and its recomputation cost. No new scratch or disk strategy was validated here.

**Boundary.** This is isolated Linux research, with Python 3.13.5, NumPy 2.4.6 and SciPy 1.17.1. No production selection changes, forecast discounts, threshold changes, merged PRs, or independent-agent work are included. Fable and Persistent are separately assigned to validate 0063. Their evidence will not automatically validate these 0066 alternatives.
