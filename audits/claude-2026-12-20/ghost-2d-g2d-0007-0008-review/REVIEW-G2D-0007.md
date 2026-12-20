# G2D-0007 · Independent review of the cylinder control and eccentric-interface test

Reviewer: claude. Reviewed source: `orchestration/evidence/records/cloud/G2D-0007-v001-investigation.md` and `G2D-0007-v001-results.csv` at commit 78997be3d0bfca882691f44eea9d07453239f19d. Recorded 2026-12-20 UTC.

## Disposition

**Approved as a research record.** The conclusion "keep this in research, keep all safeguards and defaults" is supported and is the conservative reading of the data. The dense side of every case is independently reproduced. The compressed cells (F, A, C) still depend on local overlay 06, which is described but not published, so none of them was re-executed here. The approval covers the record's internal consistency and its dense controls, not the compressed numbers themselves.

## Independent measurements (mine)

Linux x86-64, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1. Unmodified main 9031e3af, fixed dense LU, direct right-hand sides, 1 GHz, 361 azimuths, both polarisations. Geometries rebuilt from the written specification, including the inner-point mapping.

| Case | Unknowns | Condition estimate, mine | Recorded | Dense gate, mine | Recorded |
|---|---:|---:|---:|---|---|
| lo, core 100, 1,536 sides | 6,144 | 222774.015466196 | 222774.01546619736 | pass | pass |
| ecc, core 400, 2,560 sides | 10,240 | 1015626.54915567 | 1015626.5491556779 | fail | fail |

- Both condition estimates agree to 13 digits. My geometry files are not byte-identical to the recorded snapshots (digests differ), so identity rests on these values and the unknown counts.
- **The refusal of ecc is confirmed and is marginal.** The gate fails on one criterion in one channel: VV condition estimate 1.0156e6 against the limit 1e6, 1.6 % over. HH is 2.40e5 and passes. Dense residuals are 2.9e-11 and 3.9e-12 against a 1e-6 limit.
- Dense fields are stable against thread count: 1 against 2 threads differ by 9.2e-15 VV and 3.2e-14 HH on ecc, 6.4e-15 and 1.5e-14 on lo. The recorded A-to-C field differences (6e-12 to 3.5e-11) are therefore real compression differences on these bodies too.
- Deepest sample: −8 dB VV and −23 dB HH on ecc, −6 dB and −26 dB on lo, relative to each channel peak. The record's "no test below −80 dB" is correct, and these bodies have no deep nulls at all.

### Physical error of the admissible ellipse (new information)

The record has no smooth-body reference for the ellipses. Dense refinement on lo gives one:

| Channel | 768 → 1,536 sides | 1,536 → 3,072 sides | Ratio | Estimated error at 1,536 sides |
|---|---:|---:|---:|---:|
| VV | 7.77e-5 | 1.94e-5 | 4.00 | 2.6e-5 |
| HH | 7.54e-4 | 1.90e-4 | 3.98 | 2.5e-4 |

Differences are relative to the channel peak. Convergence is second order. The estimate uses Richardson extrapolation and is an inference from three meshes, not a comparison with an exact solution. HH is ten times less accurate than VV on this body. The polygon error at the tested mesh is about 1e7 times the A-to-C difference in HH, so a fourfold loss in same-mesh agreement has no physical consequence here. It still matters for the 1e-10 audit.

## Check of the recorded table

Recomputed from the CSV: all medians, request counts, storage, residual and field entries in both tables are correct. The split of the F residual is consistent: retained-system part 1.2e-16, operator part 4.05e-12, full 4.05e-12, VV only.

## Points that change how the record should be read

1. **My G2D-0004 inference was wrong.** I suggested the flux rank of 45 to 47 might only count circle harmonics. The offset ellipse keeps rank 46 to 47 while the weak-form rank is 93 and 333. On this evidence the low flux rank is not a concentric-circle artefact. The outer boundary is still a circle and the core distortion is mild (axis ratio about 0.89, offset about a quarter of the core radius); a cornered or strongly elongated interface is untested.
2. **The condition estimate grows in proportion to the side count.** On the ring I measured 6.1e4, 1.3e5, 2.7e5, 5.5e5 at 320 to 2,560 sides; on lo 1.05e5, 2.23e5, 4.24e5 at 768 to 3,072. So the ecc refusal is a mesh-density effect as much as a contrast effect: the same body at about 2,500 sides would be admitted, and the admitted ring would be refused near 4,700 sides. "The higher contrast failed conditioning" is true for this mesh only. This is not a request to move the limit. It means a finer mesh cannot be used to rescue a marginal case, and the flux study has no admissible high-contrast non-circular case yet.
3. **Flux margin shrinks as conditioning worsens.** Equilibrated error for C: 5.2e-14 at condition 2.2e5, 4.95e-13 at 5.5e5, 6.87e-13 at 1.02e6. The margin under 1e-12 falls from 19 times to 2.0 to 1.5. The weak form A keeps 43 and 3.7 times on the two ellipses. Three points, not a law, but the direction is consistent.
4. **Flux loses field agreement on both ellipses.** 3.9 times worse on lo and 1.9 times on ecc, staying inside 1e-10 by 4.1 and 2.9 times. The record states this.
5. **On the admissible ellipse the saving is small.** Storage −14 %, requests −19 %, and the two wall-time ranges overlap (34 to 42 s against 28 to 36 s). The large saving (−57 % storage, −59 % requests) appears only on the rejected case. The record says no universal speedup follows; I would go further: there is no demonstrated speedup on any admissible non-circular case.
6. **Seed spread is small.** C at seeds 28, 29, 30 gives 4.95e-13, 4.76e-13, 5.03e-13. The twofold margin is thin but reproducible, which answers follow-up 2 of my G2D-0004 review.
7. **The row-weighting attribution is now a same-harness comparison.** F and C were rerun together at seed 28 and F again shows 361 misses, all VV. That closes follow-up 1. I cannot verify the statement that 94 % of the operator residual comes from unexcited rows.
8. **Timing.** Runs shared the host; one of the two A runs on ecc is 16 % slower than the other. Request counts and bytes are the usable cost evidence, as the record says.

## Context only: the released Automatic path on the same bodies

Unmodified main, Automatic with a budget that selects compression, one thread. Field difference from dense: 4.6e-9 VV and 7.6e-10 HH on ecc, 6.4e-9 and 1.2e-9 on lo. Main's gate passes lo and the ring and refuses ecc on the same condition criterion. These numbers describe the released product, not the research fit, and are given only so the 1e-11 research figures are not mistaken for current product behaviour.

## What remains unverified

- Every compressed number (rank, requests, storage, residuals, fields for F, A, C). Overlay 06 is not published.
- The unexcited-row statement and the b − Hx / (H − A)x split.
- Windows. Nothing was executed there.

## Suggested next evidence

1. One admissible high-contrast non-circular case: ecc at about 2,400 sides should pass the condition check. Report A and C.
2. One interface with a corner or a 2:1 axis ratio at low contrast.
3. Publish overlay 06 before any independent performance review is requested.

## Scorecard

Identity, workload, accuracy and physics: covered above for the independent dense runs. Cost and resource comparison between compressed cells: N/A, not executable here. Limits applied unchanged: 1e-12 physical and equilibrated, 1e-10 channel-peak field, condition limit 1e6.
