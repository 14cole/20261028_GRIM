# Whole-build timing at 86a884201a89e25cbbef3b55376a9099884b41f6

This is a controlled, favorable case for repeated placements. It measures a synthetic flat sheet with 5,000 copies in 100 columns by 50 rows at one-inch pitch and 200 parallel two-inch seams at 0.125 in pitch. The mesh has 500 × 500 squares split into triangles. There are 3,600 azimuths in [0,360), 13 elevations from +1 to +13 degrees, and 40 frequencies from 1 to 4 GHz inclusive. Body, off-diagonal point response and line coefficients are synthetic. Shadows are on. Rays do not graze the sheet. This is a computational load test. It says nothing about whether physical parts this close should be solved independently.

## Repeat

Use the pinned repository dependencies with Python 3.12 on Linux. Run here. Each make command writes disposable input files. Use new empty destinations. They are outside the timing interval. The second and third commands use separate Python processes. To reduce hardware contention run sequentially. The measurements here used overlapping single-thread processes in a shared four-core, 16 GiB environment. CPU availability varied appreciably. Each timing is a single observation. Ratios are indicative, especially for short jobs.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
python bench.py make full 500 3600 40
python bench.py base full
python bench.py fast full
python bench.py make test4 30 120 2
python bench.py base test4
python bench.py fast test4
python compare.py test4
python bench.py make mid 100 360 5
python bench.py base mid
python bench.py fast mid
python compare.py mid
python bench.py make scale 100 360 20
python sample.py fast scale
python sample.py base scale
python compare.py scale
python report.py full
```

The first make number is the squares per side, followed by azimuths and frequencies. All cases retain all 5,000 points, 200 lines and 13 elevations. The driver times creating Vehicle, importing both CSVs and all the work through saving the whole, parts and built recipe. It includes validation, hashing, shadow tracing, assembly and file output. Timing excludes Python startup, imports, prototype installation, fixture generation, and the later comparison. Peak memory is the process high-water RSS, including imports. Both versions use the same timing wrapper. Input checks and the workload acknowledgment remain in place. The estimated time of a single numerical function is never used as the reported build time.

summary.csv records elapsed seconds until first field sum, cumulative time inside those sums, total seconds and peak MiB. The per-run files give cumulative time and peak memory at each stage. The sampled scale run records inclusive Python stack occurrences on a timer. It can miss code holding the interpreter lock and is intended for locating costs only. Both large runs used just the stage timestamps. The error files compare every saved complex field with the baseline, giving per-frequency maxima, the look with the greatest absolute dB change and counts within 3 dB. In full_az.csv the dB maximum is taken separately at each azimuth across all frequencies, elevations and polarizations. Depth is below the baseline peak for that channel, elevation and frequency. The largest absolute complex discrepancy need not be at the largest dB discrepancy. Both files use F in m, with RCS equal to 4π times its magnitude squared.

## What changed

fast.py installs a process-local wrapper around sum_features, outside the repository implementation. For equal pattern identity, roll, normal, sidedness and packed visibility, an exact Cartesian product of phase centers lets the coherent sum factor into one sum per axis. The prototype evaluates the pattern at zero once and multiplies by those sums. Likewise a translated line with identical orientation, amplitude data, segment geometry, settings and visibility has the original field times its two-way translation phase. The wrapper compares whole-piece masks and rejects partial intervals. Shadow rays are still traced before reuse. The original field sum handles unsupported point groups and nonmatching lines are still computed individually. The grouping changes accumulation order. The plan, files and on-disk physics inputs stay intact.

The prototype is specific to this fixture and the export call signature. It assumes each candidate group covers the entire family. Do not apply the geometric-series shortcut at exact grating orders without reducing its argument modulo 2π or using explicit phase sums. Here the largest inter-element phase step is below 2π. The direct summation path handles nonuniform Cartesian spacing. This experiment does not generalize to rotated copies on curved skin, different occlusions, partial masks or the per-placement inspector. Grouping can change progress and cancellation granularity. Close to a true cancellation an extremely small complex difference can produce a large dB ratio. Budget for grouping and equality tests, and keep the original path when they fail or cost more than the sum they replace.
