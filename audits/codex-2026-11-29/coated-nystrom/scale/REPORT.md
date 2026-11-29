# Separate 15 GHz check on the same literal coating

We raised the frequency from 2.5 to 15 GHz on the asymmetric ten-edge dielectric, eight-edge core geometry. Materials and physical coordinates were unchanged. The outer width is 109.54 mm, about 5.48 free-space wavelengths at 15 GHz. Every run solves both polarizations at 180 monostatic directions. This scale exceeds the baseline electrical width by a factor of six. A 20-foot span at the same frequency would be about 305 wavelengths.

We enabled the same experimental angular-field refinement policy at 0.1% and 0.01%. We also ran the production standard certified workflow with pinned Dense and Compressed factorizations. The table uses two fresh processes per route measuring the actual .geo to .grim path in balanced forward/reverse order on CPU 3. Each candidate's geometry, materials, level-by-level fields and exported fields were checked against separate inner runs after the clock stopped. GHOST's standard certification metric and the two candidate stopping tolerances are different. The field-error comparison uses a common independent 6,114-unknown cubic Galerkin reference derived from the same literal contours.

| Route | File-to-file seconds, both runs | Median peak RSS, MiB | Achieved complex field mismatch, TE / TM |
|---|---|---:|---:|
| Shipping standard, Dense | 3.78, 4.05 | 144.1 | 0.00441% / 0.00311% |
| Shipping standard, Compressed | 6.82, 6.64 | 140.0 | 0.00441% / 0.00311% |
| Experimental Nyström, 0.1% target | 3.45, 3.48 | 198.4 | 0.00449% / 0.00520% |
| Experimental Nyström, 0.01% target | 10.14, 10.02 | 380.6 | 0.00334% / 0.00274% |

Tightening the candidate target raised its final matrix from 1,344 to 2,016 unknowns per polarization and its charged number of full solves from seven to nine levels. The tighter result required about 2.57 times the standard Dense wall time and 2.64 times its RAM. All four comparisons had measured mismatch below 0.01%. The last cubic-reference mesh change was 0.00323% TE and 0.00299% TM. The difference between the 3,628-unknown quadratic reference and 6,114-unknown cubic reference was 0.00780% and 0.00770%. These uncertainties are substantial for ranking very small field differences. This is one geometry, one real frequency and one host. The results do not establish absolute continuum error or large-body scaling.

Earlier separate laps ran under different shared-host load and are retained in runs/ with repeats 1 and 2; they took longer on several routes. The table uses complete comparably charged, interleaved repeats 3 and 4 only. No time is claimed for optional extra physical constraints or for a geometry that requires another formulation.

From scale/ run prepare.py, then the following commands in a fresh working directory layout. run.sh performs the first two unguarded research solves, a quadratic reference study and the initial shipping timings. fine.sh runs two higher-order source references and repeat.sh reruns candidate selection. files.sh runs all four methods through the actual input/output formats.

```bash
CPU=1 bash run.sh "$CHECKOUT"
CPU=3 bash fine.sh "$CHECKOUT"
CPU=1 bash repeat.sh
CPU=3 bash files.sh "$CHECKOUT"
python compare.py
```
