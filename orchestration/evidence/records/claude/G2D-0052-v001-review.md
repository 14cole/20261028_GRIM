# G2D-0052 · Independent review of the scale study

**Disposition: approved as research, with a narrower reading of the gain.** The benefit survives at 10,000–12,000 unknowns on my own shapes, but it is smaller and much more variable than on small problems: per-shape medians from −2.4% to −14.7%, median −6.6%. Accuracy is unchanged between arms on every full-row audit. The known failure on the offset two-layer body is still there, identical on both arms, and Cloud's sampled row check cannot see that kind of failure. Integration stays on hold.

Reviewed evidence: scale study at 9ba06712, frozen kernel 62f2efad as packaged at 70192d4c, solver main 9031e3af.

Supporting files: https://github.com/14cole/20261028_GRIM/tree/61c81d1d5313e2db16c7a679032b279a964edb87/audits/claude-2026-12-20/ghost-2d-g2d-0051-review

Supporting scripts and raw results are shared with the G2D-0051 review folder (`../ghost-2d-g2d-0051-review/`).

## My large shapes

Five shapes fixed before timing, none from Cloud's set, automatic dispatch, one thread, one frequency, 361 angles, both polarizations. Two alternating pairs each in fresh processes.

| Shape | Unknowns | Backend | Wall change per pair | Median | Assembly | Stock → new, s |
|---|---|---|---|---|---|---|
| Sharp star conductor | 10,126 | hierarchical | −17.4, −12.0 | −14.7% | −18.2% | 42.1 → 35.9 |
| Uneven lossy magnetic body | 12,000 | hierarchical | −14.5, −8.2 | −11.3% | −16.4% | 55.1 → 48.9 |
| Toothed conductor | 9,754 | hierarchical | −8.1, −5.0 | −6.6% | −8.9% | 47.2 → 44.1 |
| Offset two-layer dielectric | 12,000 | hierarchical | −9.6, −0.2 | −4.9% | −10.9% | 63.3 → 60.2 |
| Mixed dielectrics with sheet | 8,593 | dense | −0.8, −4.1 | −2.4% | −9.3% | 91.9 → 89.6 |

- All 10 pairs were faster, but two by less than 1%.
- **The dense case near the size limit gains almost nothing** because factorization, not assembly, dominates its 90 s. Cloud's four cases were all hierarchical, so their study does not show this.
- **Pairs of the same shape differ by up to 9 points** (−9.6% and −0.2% on the two-layer body). The two single-observation rows in Cloud's table (lossy magnetic, offset two-layer) should not be read as measurements of the gain. Cloud says the same.
- Cloud's repeated results (−6.9% and −6.5%) sit at my median. I recomputed both from their timing record, along with the assembly, factorization and memory columns: all match.
- Across my 31 pairs (small and large), summed solver time fell from 672 s to 622 s (−7.5%). Peak memory changed by less than 0.3% on every large shape.

## Accuracy at scale

Every delivered column of four of my five large shapes was checked against the unmodified dense operator with direct right-hand sides, on both arms (the star was captured but not audited).

| Shape | Field change vs stock | Field vs dense: stock / new | Physical: stock / new | Equilibrated: stock / new | Equilibrated misses of 722 |
|---|---|---|---|---|---|
| Toothed conductor | 7.9e-15 | 2.2e-12 / 2.2e-12 | 2.2e-13 / 2.2e-13 | 6.0e-14 / 6.0e-14 | 0 / 0 |
| Mixed dielectrics with sheet | 3.0e-13 | 4.2e-13 / 3.8e-13 | 3.2e-14 / 3.6e-14 | 2.6e-15 / 2.8e-15 | 0 / 0 |
| Uneven lossy magnetic body | 4.7e-15 | 1.9e-11 / 1.9e-11 | 3.8e-15 / 3.8e-15 | 1.4e-13 / 1.4e-13 | 0 / 0 |
| Offset two-layer dielectric | 3.6e-14 | 9.0e-11 / 9.0e-11 | 2.5e-13 / 2.5e-13 | **3.3e-12 / 3.3e-12** | **722 / 722** |

- **The kernel introduces no regression at scale.** Ranks and coefficient counts are identical between arms.
- **The two-layer failure is inherited and unresolved.** All 722 columns miss the equilibrated limit by a factor of 3.3 on both arms, the solver's own gate passes, and the field error against dense is 9.0e-11, nine tenths of the 1e-10 limit.
- **Cloud's sampled row check would not catch it.** That check measures a physical residual, and the physical residual on this body passes comfortably (2.5e-13) while the equilibrated one fails. So "all 2,888 columns passed the sampled physical check" on their 15,000-unknown version of this body says nothing about the failure mode already on record. Cloud's summary acknowledges the limit; I am confirming it with the actual numbers. The full-row 15k audit that Cloud owns under G2D-0054 is the right test and I did not duplicate it.

## What the study supports

- Supported: a real assembly saving of roughly 9–18% at this size on hierarchical solves, giving a wall saving that is positive but workload-dependent.
- Not supported: a single percentage for large problems; any gain on dense solves near the size limit; any accuracy improvement; any statement about Windows, sweeps or concurrency.
- Reciprocity, power and the continuous-reference comparison in Cloud's record were read, not rerun. They test the discretisation, which the kernel changes only at rounding level.

## Weaknesses of this review

- Two pairs per large shape, two concurrent lanes on a four-core host; factorization times moved by up to 12% between arms for no reason attributable to the kernel, which shows the noise level.
- My largest systems are 12,000 unknowns, below Cloud's 15,000; I did not run 15k–30k.
- One frequency per shape, Linux only.
- The star's large capture was not given a full-row audit.

## Files

See `../ghost-2d-g2d-0051-review/scripts` and `results` (`summary.txt` holds both tables).
