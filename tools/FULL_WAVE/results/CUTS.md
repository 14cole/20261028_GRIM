# Strip boundaries and diagonal thresholds on complete problems

Linux x64, AMD EPYC 9V74 80-Core Processor with a four-core quota. Four native and BLAS threads. Run each solve in a fresh process. The last front-1536 repeat overlapped short mesh-only diagnostics during factorization. Exclude that timing from speed claims. Wall time includes mesh construction and the sweep on the 100 inch assembly rocket. Peak MiB includes scoring. Compare all four fields on 360 azimuths at zero elevation. The cross-polarized amplitudes should be zero in this cut. Record their maximum magnitude in meters. The 40 dB floor is relative to the joint peak of the co-polar reference amplitudes. [All complex fields](cut_fields.csv).

Loaded is an opaque 100 + 15j Ω boundary with two currents. PEC is bare metal with a combined field and a nonsymmetric matrix. Layer resolves a 2 mm isotropic coating with εr = 2.72 − 0.08j and μr = 1.15 − 0.02j over metal. See [the layer model](COATING.md). Loaded uses the uncompressed survey controls in loaded_dense.jsonl, PEC the corresponding control in rocket_mixed.jsonl. Layer uses a prior survey solve on disk from `5e5000a`. The [miter repair](MITER.md) added eight paired edge midpoints to the current survey mesh, changing the count from 56,772 to 56,844. Compare the threshold trials directly as well. These tests measure numerical changes. **Physical accuracy is unknown.**

## Partition rule

Sort a single physical set of rows along the long axis. Even keeps the original equal counts. Front counts the actual physical basis supports crossing the candidate plane. The halo statistic is the geometric mean of the number of row centers on each side of the plane within a chosen distance. Compute that statistic at 0.16 and 0.55 wavelengths. Normalize each of the three costs by its median, with a minimum denominator of one. Halo uses 70% of the shorter cost and 30% of the longer. Both uses weights 0.5, 0.35 and 0.15 for front, short and long respectively. Discourage separating coincident centers. Constrain each final physical strip to ±20% of the mean, rounded outward. Loose allows ±39% with the same combined costs. Place the central cut first and recurse with the [balance penalties](../checks/cut_cost.py). Keep identical boundaries in every sector. Leave basis order and sector membership unchanged.

Each label gives material, GHz, nominal leaf size, rule and minimum eligible size for a checked packed diagonal. A repeat suffix marks a new invocation. PEC has no such diagonal. See [individual sector replays](TREES.md) and [packed factor checks](LEAVES.md). Front and short sum the raw costs at the chosen internal boundaries. Sizes are sector leaf counts before any dense fallback. Rank is the largest retained rank, blocks and factors use decimal MB. Factor storage sums over all sectors although sectors are released after use.

| Run | Currents | Leaves min/max | Front | Short | Packed successes / tries | Rank | Blocks MB | Factors MB | MiB | Wall s |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| loaded-1.5-1280-even-1536 | 13,272 | 397 / 860 | 146 | 94.7 | 1 / 1 | 203 | 73.8 | 80.7 | 295.6 | 8.52 |
| loaded-1.5-1280-even-768 | 13,272 | 397 / 860 | 146 | 94.7 | 7 / 7 | 203 | 73.8 | 68.7 | 295.0 | 7.59 |
| loaded-1.5-1280-both-768 | 13,272 | 363 / 994 | 130 | 78.8 | 6 / 6 | 201 | 73.4 | 69.8 | 295.3 | 10.53 |
| loaded-1.5-1280-loose-768 | 13,272 | 276 / 1168 | 106 | 67.9 | 6 / 6 | 282 | 72.5 | 70.9 | 280.8 | 7.94 |
| loaded-3-1280-even-768 | 49,536 | 359 / 808 | 1356 | 855.6 | 22 / 22 | 946 | 579.0 | 602.6 | 1368.9 | 45.18 |
| loaded-3-1280-even-1536 | 49,536 | 359 / 808 | 1356 | 855.6 | 8 / 8 | 946 | 579.0 | 638.1 | 1336.5 | 44.26 |
| loaded-3-1280-loose-768 | 49,536 | 234 / 1106 | 1134 | 733.3 | 26 / 26 | 635 | 560.6 | 575.4 | 1420.9 | 46.91 |
| loaded-3-1280-both-768 | 49,536 | 307 / 940 | 1234 | 781.7 | 22 / 22 | 834 | 571.1 | 597.0 | 1419.6 | 45.60 |
| loaded-3-1280-front-768 | 49,536 | 315 / 892 | 1242 | 856.7 | 24 / 24 | 858 | 564.9 | 581.8 | 1351.3 | 41.04 |
| loaded-3-1280-halo-768 | 49,536 | 307 / 964 | 1266 | 781.1 | 22 / 22 | 811 | 566.1 | 594.3 | 1322.5 | 47.98 |
| pec-3-1280-even-1536 | 24,768 | 331 / 807 | 321 | 200.4 | 0 / 0 | 493 | 254.7 | 282.5 | 903.0 | 19.96 |
| pec-3-1280-both-1536 | 24,768 | 288 / 917 | 281 | 178.4 | 0 / 0 | 440 | 254.4 | 279.9 | 843.9 | 19.96 |
| pec-3-1280-loose-1536 | 24,768 | 227 / 1076 | 255 | 159.8 | 0 / 0 | 339 | 254.0 | 276.4 | 866.8 | 23.18 |
| layer-1.5-1280-even-1536 | 56,844 | 396 / 940 | 1844 | 2060.2 | 7 / 12 | 1,321 | 822.4 | 945.3 | 1517.1 | 114.99 |
| layer-1.5-1280-even-768 | 56,844 | 396 / 940 | 1844 | 2060.2 | 24 / 32 | 1,321 | 822.4 | 907.2 | 1541.1 | 134.64 |
| loaded-3-1280-front-768-repeat | 49,536 | 315 / 892 | 1242 | 856.7 | 24 / 24 | 858 | 564.9 | 581.8 | 1356.4 | 41.62 |
| loaded-3-1280-even-1536-repeat | 49,536 | 359 / 808 | 1356 | 855.6 | 8 / 8 | 946 | 579.0 | 638.1 | 1337.3 | 53.19 |
| loaded-3-1280-even-768-repeat | 49,536 | 359 / 808 | 1356 | 855.6 | 22 / 22 | 946 | 579.0 | 602.6 | 1369.6 | 44.59 |
| loaded-3-1280-front-1536-repeat | 49,536 | 315 / 892 | 1242 | 856.7 | 6 / 6 | 858 | 564.9 | 628.1 | 1344.2 | 56.77 |

## Sensitivity over every direction

Shared control is the archived field above. Fixed layout is the even run with a 1,536 threshold at the same frequency, leaf size and material. Use one ratio floor of 1e−15 times peak for magnitude comparisons.

| Run | Projected residual | Shared worst dB | Shared weak dB | Fixed worst dB | Fixed weak dB | Fixed ΔF / peak | Cross m |
|:---|---:|---:|---:|---:|---:|---:|---:|
| loaded-1.5-1280-even-1536 | 1.245e-06 | 0.00011125 | 0.0024193 | 0 | 0 | 0 | 3.496e-16 |
| loaded-1.5-1280-even-768 | 1.146e-06 | 0.00012271 | 0.0022862 | 6.7602e-05 | 0.00016654 | 2.186e-07 | 3.496e-16 |
| loaded-1.5-1280-both-768 | 1.113e-06 | 0.00012612 | 0.001066 | 0.00014087 | 0.0013533 | 4.27e-07 | 3.496e-16 |
| loaded-1.5-1280-loose-768 | 1.078e-06 | 0.00014114 | 0.002423 | 0.00013626 | 0.00058846 | 4.318e-07 | 3.496e-16 |
| loaded-3-1280-even-768 | 1.651e-06 | 0.00024198 | 0.0016856 | 0.00013339 | 0.00081343 | 1.968e-07 | 4.489e-16 |
| loaded-3-1280-even-1536 | 1.625e-06 | 0.00027737 | 0.0015279 | 0 | 0 | 0 | 4.489e-16 |
| loaded-3-1280-loose-768 | 1.582e-06 | 0.00021665 | 0.0016345 | 0.00027373 | 0.0023704 | 7.057e-07 | 4.489e-16 |
| loaded-3-1280-both-768 | 1.662e-06 | 0.00021274 | 0.0016383 | 0.00034919 | 0.0025858 | 7.66e-07 | 4.489e-16 |
| loaded-3-1280-front-768 | 1.683e-06 | 0.00050331 | 0.0017396 | 0.00045871 | 0.0015354 | 6.922e-07 | 4.489e-16 |
| loaded-3-1280-halo-768 | 1.595e-06 | 0.00024093 | 0.0018002 | 0.00033095 | 0.0025625 | 7.08e-07 | 4.489e-16 |
| pec-3-1280-even-1536 | 4.518e-06 | 0.014303 | 0.024814 | 0 | 0 | 0 | 7.527e-16 |
| pec-3-1280-both-1536 | 3.978e-06 | 0.014193 | 0.024693 | 0.00039125 | 0.0010716 | 1.052e-06 | 7.527e-16 |
| pec-3-1280-loose-1536 | 3.627e-06 | 0.014215 | 0.025049 | 0.00075383 | 0.0013185 | 1.036e-06 | 7.527e-16 |
| layer-1.5-1280-even-1536 | 1.01e-05 | 3.8663 | 4.7431 | 0 | 0 | 0 | 2.712e-16 |
| layer-1.5-1280-even-768 | 1.04e-05 | 3.8663 | 4.7433 | 0.00015065 | 0.00015138 | 6.041e-07 | 2.712e-16 |
| loaded-3-1280-front-768-repeat | 1.683e-06 | 0.00050331 | 0.0017396 | 0.00045871 | 0.0015354 | 6.922e-07 | 4.489e-16 |
| loaded-3-1280-even-1536-repeat | 1.625e-06 | 0.00027737 | 0.0015279 | 0 | 0 | 0 | 4.489e-16 |
| loaded-3-1280-even-768-repeat | 1.651e-06 | 0.00024198 | 0.0016856 | 0.00013339 | 0.00081343 | 1.968e-07 | 4.489e-16 |
| loaded-3-1280-front-1536-repeat | 1.663e-06 | 0.0003778 | 0.0015137 | 0.00033321 | 0.00088147 | 6.653e-07 | 4.489e-16 |

### Changes over 3 dB from the earlier layer mesh

Current minus earlier, with negative values indicating a smaller return. This comparison also spans changes in integrals, processor paths and storage.

| Azimuth | Channel | Change dB | Below floor |
|---:|:---|---:|:---|
| 36° | VV | -3.86631 | No |
| 144° | VV | -3.86630 | No |
| 206° | HH | 4.74311 | Yes |
| 334° | HH | 4.74311 | Yes |

## Profile

Elapsed seconds in selected disjoint stages. Check the raw records for all stages, actual boundary positions and counts, interpolation acceptance, memory and pivot growth.

| Run | Integration | Projection into sectors | Compression | Factor | Solve | Integrated % |
|:---|---:|---:|---:|---:|---:|---:|
| loaded-1.5-1280-even-1536 | 2.942 | 0.361 | 0.643 | 1.210 | 0.527 | 60.9% |
| loaded-1.5-1280-even-768 | 2.688 | 0.295 | 0.332 | 1.345 | 0.650 | 60.9% |
| loaded-1.5-1280-both-768 | 3.678 | 0.765 | 0.710 | 1.063 | 0.744 | 59.8% |
| loaded-1.5-1280-loose-768 | 3.008 | 0.357 | 0.685 | 1.092 | 0.475 | 67.6% |
| loaded-3-1280-even-768 | 17.978 | 3.374 | 4.568 | 10.996 | 1.453 | 49.2% |
| loaded-3-1280-even-1536 | 18.020 | 3.374 | 5.002 | 8.925 | 1.328 | 49.2% |
| loaded-3-1280-loose-768 | 19.321 | 3.798 | 5.156 | 9.040 | 1.303 | 47.5% |
| loaded-3-1280-both-768 | 19.201 | 3.733 | 5.394 | 8.230 | 1.222 | 51.0% |
| loaded-3-1280-front-768 | 17.293 | 3.136 | 4.207 | 8.306 | 1.395 | 49.3% |
| loaded-3-1280-halo-768 | 18.380 | 3.494 | 4.737 | 11.671 | 1.751 | 49.1% |
| pec-3-1280-even-1536 | 8.197 | 1.633 | 2.299 | 2.069 | 0.753 | 73.2% |
| pec-3-1280-both-1536 | 7.804 | 1.640 | 1.881 | 2.500 | 0.819 | 72.3% |
| pec-3-1280-loose-1536 | 9.391 | 1.834 | 2.830 | 2.342 | 0.759 | 72.9% |
| layer-1.5-1280-even-1536 | 77.684 | 3.237 | 8.088 | 17.117 | 1.255 | 57.0% |
| layer-1.5-1280-even-768 | 90.179 | 4.128 | 10.460 | 18.690 | 1.454 | 57.0% |
| loaded-3-1280-front-768-repeat | 17.204 | 2.967 | 3.987 | 8.953 | 1.482 | 49.3% |
| loaded-3-1280-even-1536-repeat | 21.808 | 4.445 | 6.296 | 9.756 | 2.529 | 49.2% |
| loaded-3-1280-even-768-repeat | 18.450 | 3.245 | 4.963 | 8.982 | 1.391 | 49.2% |
| loaded-3-1280-front-1536-repeat | 17.721 | 3.515 | 5.246 | 18.444 | 2.940 | 49.3% |

* pec-3-1280-even-1536 — Exterior fields fail to cancel inside the body (maximum 0.205 times the incident field). Check mesh resolution, resonances and material interfaces
* pec-3-1280-both-1536 — Exterior fields fail to cancel inside the body (maximum 0.205 times the incident field). Check mesh resolution, resonances and material interfaces
* pec-3-1280-loose-1536 — Exterior fields fail to cancel inside the body (maximum 0.205 times the incident field). Check mesh resolution, resonances and material interfaces
* layer-1.5-1280-even-1536 — Long coating miter at a sharp edge. Check the modeled tip against the physical part
* layer-1.5-1280-even-768 — Long coating miter at a sharp edge. Check the modeled tip against the physical part

## Decision

The smaller packed threshold saved factor storage on the loaded and layer runs. It increased time on the resolved layer. With the front rule at 3 GHz the loaded case ran faster twice than the original even cuts. The front rule also increased the maximum change through the floor on this solver comparison. Keep the even partition and 1,536 threshold as defaults. Retain front cuts as an experiment pending a test on additional bodies.

## Reproduce from tools/FULL_WAVE

The last command uses only the committed files. For the production controls see [the coating runs](COATING.md) and [the historical rocket controls](ROCKET.md). Use their original revisions for the archived numbers.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -m checks.coated_suite loaded dense --ghz 1.5 3 --options '{"algorithm":"dense"}'
python -m checks.coated_suite layer survey --ghz 1.5 --options '{"miter_limit":12,"scratch_dir":"scratch","cache_waves":true}'
python -m checks.rocket_suite run mixed --ghz 3 --options '{"quality":"survey","algorithm":"dense"}'
(
  python -m checks.cut_cost even --kind loaded --ghz 1.5 --leaf 1280 --threshold 1536 --reference loaded-dense --tag even-1536 || exit
  python -m checks.cut_cost even --kind loaded --ghz 1.5 --leaf 1280 --threshold 768 --reference loaded-dense --tag even-768 || exit
  python -m checks.cut_cost both --kind loaded --ghz 1.5 --leaf 1280 --threshold 768 --reference loaded-dense --tag both-768 || exit
  python -m checks.cut_cost loose --kind loaded --ghz 1.5 --leaf 1280 --threshold 768 --reference loaded-dense --tag loose-768 || exit
  python -m checks.cut_cost even --kind loaded --ghz 3 --leaf 1280 --threshold 768 --reference loaded-dense --tag even-768 || exit
  python -m checks.cut_cost even --kind loaded --ghz 3 --leaf 1280 --threshold 1536 --reference loaded-dense --tag even-1536 || exit
  python -m checks.cut_cost loose --kind loaded --ghz 3 --leaf 1280 --threshold 768 --reference loaded-dense --tag loose-768 || exit
  python -m checks.cut_cost both --kind loaded --ghz 3 --leaf 1280 --threshold 768 --reference loaded-dense --tag both-768 || exit
  python -m checks.cut_cost front --kind loaded --ghz 3 --leaf 1280 --threshold 768 --reference loaded-dense --tag front-768 || exit
  python -m checks.cut_cost halo --kind loaded --ghz 3 --leaf 1280 --threshold 768 --reference loaded-dense --tag halo-768 || exit
  python -m checks.cut_cost even --kind pec --ghz 3 --leaf 1280 --threshold 1536 --reference mixed --tag even-1536 || exit
  python -m checks.cut_cost both --kind pec --ghz 3 --leaf 1280 --threshold 1536 --reference mixed --tag both-1536 || exit
  python -m checks.cut_cost loose --kind pec --ghz 3 --leaf 1280 --threshold 1536 --reference mixed --tag loose-1536 || exit
  python -m checks.cut_cost even --kind layer --ghz 1.5 --leaf 1280 --threshold 1536 --reference layer-survey --tag even-1536 || exit
  python -m checks.cut_cost even --kind layer --ghz 1.5 --leaf 1280 --threshold 768 --reference layer-survey --tag even-768 || exit
) >results/cut_runs.jsonl
(
  python -m checks.cut_cost front --kind loaded --ghz 3 --leaf 1280 --threshold 768 --reference loaded-dense --tag front-768-repeat || exit
  python -m checks.cut_cost even --kind loaded --ghz 3 --leaf 1280 --threshold 1536 --reference loaded-dense --tag even-1536-repeat || exit
  python -m checks.cut_cost even --kind loaded --ghz 3 --leaf 1280 --threshold 768 --reference loaded-dense --tag even-768-repeat || exit
  python -m checks.cut_cost front --kind loaded --ghz 3 --leaf 1280 --threshold 1536 --reference loaded-dense --tag front-1536-repeat || exit
) >results/cut_repeat.jsonl
python -m checks.cut_report results/cut_runs.jsonl results/cut_repeat.jsonl --collect
python -m checks.cut_report results/cut_runs.jsonl results/cut_repeat.jsonl
~~~
