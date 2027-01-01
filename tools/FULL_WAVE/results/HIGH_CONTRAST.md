# A high-contrast sphere after linear convergence

Revisit the large error in [the volume iteration study](RECURRENCE.md). Use k₀a = 2.3, εᵣ = 5.9 and μᵣ = 1.05 on the same lossless sphere. Illuminate at azimuth 23° and elevation 17°. Compare all four channels on 168 receive directions with the smooth-sphere series. Each job starts from the same translated triangulation. Explicit volume settings keep the diagonal ε on a tensor grid. Scalar input selects the transmission surface currents. The final trial gives the same diagonal ε without volume settings. The residual is a check on each discrete system. Only the comparison with the series tests the complete solution.

Linux x64, AMD EPYC 9V74 80-Core Processor, one native worker, one BLAS thread, four-core quota shared with other jobs. Peak RSS includes the reference and interpreter. The fixed-grid experiment excludes the energy check. The other solves include lossless balance.

## Historical plans

Give current counts on the surfaces and box sizes for volume grids. The volume plans here used 20 inner steps. See the [revised timing calibration](VOLUME_TIME.md) for later estimates. The automatic GMRES forecast on this model is included for the storage comparison.

| Method | Quality | Dimensions | Planned MiB | Planned s |
|:---|:---|:---|---:|---:|
| surface | standard | 6,336 | 456.6 | 20.92 |
| compact | standard | 44 × 44 × 44 | 561.4 | 22.22 |
| compact | standard | 71 × 71 × 71 | 2018.5 | 99.38 |
| auto | standard | 44 × 44 × 44 | 678.4 | 22.22 |
| auto | standard | 71 × 71 × 71 | 2510.0 | 99.38 |
| surface | fine | 16,368 | 1296.7 | 296.22 |

## Measurements

Volume jobs select compact iteration. Give the finer solve size, linear residual and power violation on the direct grid in a two-grid job. Timings cover both grids. The last column gives the largest complex error of the returned result relative to the series peak.

| Request | Unknowns | Wall s | CPU s | MiB | Residual | Energy | Max ΔF |
|:---|---:|---:|---:|---:|---:|---:|---:|
| Fixed grid | 22,608 | 18.77 | 12.35 | 91.9 | 1.72e-07 | — | 0.88604 |
| Automatic grids | 1,192,602 | 949.61 | 551.80 | 1081.7 | 1.72e-07 | 0.0002932 | 0.059552 |
| Surface | 6,336 | 55.87 | 11.22 | 253.8 | 7.243e-15 | 5.671e-05 | 0.012264 |
| Fine surface | 16,368 | 165.25 | 74.99 | 868.3 | 1.28e-14 | 3.984e-09 | 0.012669 |
| Automatic tensor | 6,336 | 32.28 | 11.30 | 254.2 | 7.243e-15 | 5.671e-05 | 0.012264 |

## Angular errors

Use the series peak across all four channels. Above the −40 dB floor give the percentage within 1 dB and the maximum absolute error. Report weaker finite returns separately. Count misses over 3 dB on either side. Zero weak error can mean there are no finite weaker samples. Treat series returns below 10⁻¹² of peak as nulls and show leakage in meters. The [full grid](high_contrast_fields.csv) leaves the dB column blank at nulls.

| Solution | Within 1 dB | Worst dB | Weak dB | Over 3 dB | Null m | Worst az/el/channel |
|:---|---:|---:|---:|---:|---:|:---|
| Fixed grid | 11.646% | 23.811 | 0 | 417/0 | 0.032502 | -52/38/VH |
| Coarse direct | 63.199% | 8.4981 | 0 | 47/0 | 0.0038112 | -52/38/VH |
| Fine direct | 87.578% | 4.7862 | 0 | 9/0 | 0.0017396 | -52/38/VH |
| Automatic grids | 88.199% | 8.8754 | 0 | 12/0 | 0.0017969 | 98/38/VH |
| Surface | 100.000% | 0.70759 | 0 | 0/0 | 1.5212e-05 | -52/65/VV |
| Fine surface | 100.000% | 0.73062 | 0 | 0/0 | 9.4962e-06 | -52/65/VV |
| Automatic tensor | 100.000% | 0.70759 | 0 | 0/0 | 1.5212e-05 | -52/65/VV |

The exact reduction to scalar input changed the field by at most 0 m relative to direct scalar input. Keep the surface calculation on this problem. The two-grid volume extrapolation worsened the largest error of the fine direct field. The grid change flagged all twelve in-band misses over 3 dB. Exact reduction does not carry over to a spatially varying or genuinely anisotropic body.

## Warnings

* Fixed grid — Fewer than twelve cells per internal wavelength
* Fixed grid — High-contrast volume model requires a convergence check
* Fixed grid — Experimental volume discretization. Check by increasing volume_cells
* Automatic grids — High-contrast volume model requires a convergence check
* Automatic grids — 131 samples differ by over 1 dB under refinement
* Automatic grids — 10 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement
* Automatic grids — Complex field changed by more than 5% of peak under refinement
* Automatic grids — 90 additional samples passed the magnitude check but changed in phase enough to exceed the local complex tolerance
* Surface — Geometry sensitivity at 4 samples near larger returns. Check HH at az -127, el -61 degrees and inspect fullwave.review --motion
* Automatic tensor — Geometry sensitivity at 4 samples near larger returns. Check HH at az -127, el -61 degrees and inspect fullwave.review --motion

## Repeat from tools/FULL_WAVE

Regenerate the fixed-grid trial in [RECURRENCE](RECURRENCE.md). New plans use the revised timing model.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for arg in surface compact auto "surface --quality fine"; do
  nice -n 19 python -m checks.contrast_check contrast $arg --plan || exit
done >results/contrast_plans.jsonl
nice -n 19 python -m checks.contrast_check contrast compact >results/contrast_volume.jsonl
for q in standard fine; do
  nice -n 19 python -m checks.contrast_check contrast surface --quality "$q" || exit
done >results/contrast_surface.jsonl
nice -n 19 python -m checks.contrast_check contrast tensor >results/contrast_routed.jsonl
python -m checks.high_contrast_report
~~~
