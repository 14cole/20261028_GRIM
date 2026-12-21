# G2D-0039 independent review: native P1 assembly across geometry families

Reviewed evidence: `60e7d7f4c367bcf67355b1f89a28b2b7e5d5f167` (hashes verified), patch `native-p1.patch` sha256 `f99bd39f…fa85` from `75cf5080`, base `9031e3af`. Research only.

Disposition: **approved as a research record**. The screening result is real on shapes the cloud never saw. It is a small-dense-system result and it is not evidence of software readiness.

## What I ran myself (Linux x86-64, 4 cores, Python 3.13, NumPy 2.4.6, SciPy 1.17.1, GCC 13.3.0)

| Check | Result |
|---|---|
| Scores recomputed from the raw timing lines with my own script | All match: −11.40% solver, −11.40% without the airfoil, −11.19% second members, −11.35 to −11.46% leave-one-family-out, 46/48 wins, worst pair +17.23% (fin), assembly −23.72%, totals 92.50 → 82.87 s. |
| Ten unseen shapes, fixed and hashed before timing | PEC circle, PEC eight-point star, impedance bean, two open sheets (curved and tapered), dielectric ring with a core, asymmetric two-interface dielectric, dielectric with an impedance-backed insert, two dielectrics plus a detached sheet, and two larger cases (3,246 and 3,600 unknowns). |
| Same answers? | Yes. Base and patched fields are bit-identical on all ten, with the patched library built by a different compiler from the cloud's. The new native routines were called in every case. |
| Direct dense control on the same mesh | Largest difference 8.5e-14 of channel peak; zero columns over 1e-10. All gates pass; largest condition estimate 41,358. |
| Physical controls | PEC circle against the exact series: 5.8e-5 / 5.1e-5. Dielectric ring against my series: 2.6e-4 / 4.8e-4. Asymmetric dielectric against my separate reference solver: 7.5e-4 / 5.1e-4 at 1,200 unknowns and 8.3e-5 / 5.8e-5 at 3,600. These are mesh errors, identical for both builds. |
| Timing, five alternating fresh-process pairs per shape | Median of case medians: solver −12.49%, assembly −22.26%, whole process including start-up −11.75%, peak memory +0.18%. Using only the first three rounds, as the cloud rule does: −11.57%. |
| Totals over my 50 pairs | Solver 224.9 → 203.5 s (−9.51%). Whole process 250.7 → 228.4 s (−8.88%). |

## Worst outcomes and limits of the gain

- **Smallest effect:** the 3,600-unknown dielectric improved by only 4.29% (assembly −15.59%). Assembly is 35% of its solver time, against about 50% on the small cases. The gain shrinks as factorization grows.
- **Worst pair:** +18.66% (open sheets). Eight of 50 pairs were slower with the patch; no case median was.
- **Noise:** single pairs ranged from −38% to +19%. On the 3,246-unknown star the per-arm medians are 14.23 and 14.30 s although the paired median is −12.01%. Three pairs per case cannot bound the tails.
- **Application view:** start-up and input handling add about 0.5 s per process and are untouched, so the whole-process gain is slightly smaller than the solver gain.

## Research result against software readiness

- The patched library I built has a different hash from the cloud's (GCC 13.3.0 here, 14.2.0 there). Fields are still bit-identical, but there is no pinned binary, so each build needs its own equivalence check.
- All evidence is dense, P1, global sizing, one thread, at most 3,600 unknowns. Nothing here covers the hierarchical route above about 8,192 unknowns, higher order, adaptive sizing, several threads, full sweeps or Windows.
- The earlier G2D-0021 conditions still stand: argument checks and native manifests before any product work.

## Limits of this review

- My timings were taken on a shared cloud host with visible drift; treat them as direction and rough size only.
- My shapes were chosen by me but with the cloud panel visible; they are unseen to the cloud, not blind to me.
- I did not rerun the cloud's 16 cases or its audit; I checked its scoring from the published raw lines.
- Physical controls cover four of my ten shapes. The others have only same-mesh checks.
- No memory measurement of the whole process tree; peak is the single process.

## Files

`scripts/unseen.py` holds the shapes (sha256 in `results/unseen.sha`, recorded before timing). `results/time.jsonl` and `results/audit.jsonl` are the raw lines; `results/an.txt` and `results/rescore.txt` are the tables.
