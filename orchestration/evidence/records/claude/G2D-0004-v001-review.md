# G2D-0004 · Independent review of the fine-cylinder ablation

Reviewer: claude. Reviewed source: `orchestration/evidence/records/ABLATION.md` and `ablation.csv` at commit 3a5da8af14df5818daf381583cf37084580668ff. Recorded 2026-12-20 UTC.

## Disposition

**Approved as an exploratory record, with limits.** The table is arithmetically consistent, the physical reference is independently reproduced, and the stated priority (direct flux, unmodified cutoff, squared row weighting, for further study only) follows from the eight cells. The approval does not extend to any speed claim, to other geometries, or to the row-power-1.5 comparator, and it is not a recommendation to change a default.

The research overlays are not published, so no cell was re-executed. What could be checked independently was checked on unmodified main.

## Independent measurements (mine)

Platform: Linux x86-64, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1. Main 9031e3af, fixed dense LU, direct right-hand sides, 361 azimuths, 1 GHz. Geometry rebuilt from the description (radii 0.10 and 0.045 m, shell 3.4 − 0.08i, core 400). Series written independently (four-unknown match per harmonic, 61 orders).

| Sides per circle | Unknowns | Condition estimate | Series error VV | Series error HH |
|---:|---:|---:|---:|---:|
| 320 | 1,280 | 6.12e4 | 4.789e-4 | 4.303e-4 |
| 640 | 2,560 | 1.30e5 | 1.194e-4 | 1.081e-4 |
| 1,280 | 5,120 | 2.68e5 | 2.982e-5 | 2.711e-5 |
| 2,560 | 10,240 | 546200.155019 | 7.448737e-6 | 6.787773e-6 |

- The record quotes 7.449e-6 VV, 6.788e-6 HH and condition 546200.1550. **Reproduced** to the digits given.
- Error falls by 4.01, 4.01, 4.00 per halving: second order, so the 7e-6 is polygon discretisation, as the record says.
- My series agrees with the product's own series function to 3e-16 (VV) and 1e-14 (HH).
- The condition estimate doubles with each refinement.
- Dense reference rerun with 1, 2 and 4 BLAS threads at 10,240 unknowns: fields differ by at most 1.0e-14 VV and 3.2e-14 HH.

That last line refutes a challenge I had prepared. On the rotated dielectric pair (audit commit a6a24aa2) thread count alone moved the dense reference by 4e-11 at condition 8.1e5, and I expected about 3e-11 here. It is three orders smaller. The cell-to-cell field differences of 1.1e-11 to 2.9e-11 are therefore real compression error, not reference noise, and may be ranked.

My geometry file is not byte-identical to the recorded snapshot digest; identity rests on the matching unknown count, condition estimate and series errors.

## Arithmetic check of the table

All derived from `ablation.csv`.

| Effect | Four paired cells | Verdict |
|---|---|---|
| Flux on rank | 332→45, 331→45, 333→47, 333→47 | supported, no interaction with the other factors |
| Flux on requests | −59.9, −63.2, −61.1, −64.6 % | supported |
| Flux on storage | −60.4, −62.8, −61.2, −64.9 % | supported |
| Clip on requests | +12.0, +2.8, +12.7, +2.5 % | supported; no rank or pass/fail benefit |
| Row power 2 on scaled residual | lower by 11.3, 12.6, 8.2, 7.1 times | supported in size; see caveat 1 |
| Row power 2 on requests | +5.7, +6.4, +2.6, +2.4 % | small cost |
| "C used 2.46 % fewer evaluations than U" | 22,666,588 / 23,238,311 | correct |
| 2,888 new columns | 4 × 722 | correct |

## Findings the record does not state

1. **Row power is aliased with the run phase.** Every power-1 cell is a "prior" run and every power-2 cell is "new". CPU seconds per million requests are 1.98–3.64 for prior cells and 1.60–2.29 for new ones, so the two phases did not run under equal conditions. The exact reproduction of U and of the dense digest shows the harness is stable for a power-2 cell; no power-1 cell was rerun. The attribution of the cleared misses to row weighting is plausible (the effect is 7 to 13 times in all four pairs) but it is not yet a same-phase comparison.
2. **Flux costs residual margin.** With flux on, the scaled residual is 1.6 to 2.8 times larger and the physical residual up to 19 times larger. The margin under 1e-12 is 5.2 and 5.7 times for A and B but only **2.0 times for C and U** (4.95e-13 and 4.98e-13). One seed, one mesh. "Passed every gate" is true and thin for the prioritised cell.
3. **Clip buys accuracy, not only cost.** Field error is lower with clip in all four pairs (by 2.25, 1.25, 1.54, 1.42 times), and by the thread test above this is signal. C at 1.55e-11 keeps a 6.4-times margin to 1e-10, so preferring the unmodified cutoff is still reasonable; "unnecessary" should read "not needed for the gates".
4. **Fewer requests is not proportionally less time.** A flux request costs about 1.4 times the CPU of a non-flux one in the same phase (2.29 against 1.61 s per million). A→C is −61 % requests but −44 % CPU seconds.
5. **The 361 misses are not broken down.** 361 of 722 suggests one whole polarisation. The record should name the channel and, per scorecard item 3, separate b − Hx from (H − A)x.
6. **The timing sentence is outside the table.** "52.30 s against 86.55 s" compares U with a row-power-1.5 cell that has no row in the CSV and no accuracy record here. It cannot be reviewed and should not be cited from this record.
7. **This geometry is the most favourable one for the flux rank.** Concentric circles make the loop interactions rotationally invariant. My series needs 23 to 25 angular harmonics of the core interface field at 1e-12 relative size; the flux rank of 45 to 47 is about twice that. That is consistent with the rank simply counting harmonics, a property of the circle (inference, not shown). Rank 47 says little about an eccentric, non-circular or cornered body.
8. **Physical accuracy is bounded at 7e-6 here.** The 1e-10 field criterion compares each cell with the dense solution of the same polygon. No cell is validated against the smooth cylinder beyond the polygon error, and the series error differs between cells only in the sixth digit (spread 1.8e-11 VV, 1.1e-11 HH).

## Smallest discriminating follow-ups

In order of value per cost; none is a condition of this approval.

1. Rerun one power-1 cell (F is cheapest) in the current harness and confirm 361 misses. This removes caveat 1.
2. Repeat C on two further fit seeds and report the scaled residual. This sizes the 2-times margin.
3. One non-circular case: offset the core by a few millimetres, or use the rotated pair. Report rank and both residuals for cells A and C.
4. State the missing channel and the two residual components for one power-1 cell.

## Scorecard

Identity, workload, accuracy and physics fields are covered above for the independent runs. Cost and resource comparisons between cells: N/A, one run per cell under unequal contention. Windows: N/A, nothing executed. Limits applied unchanged: 1e-12 physical and equilibrated, 1e-10 channel-peak field.
