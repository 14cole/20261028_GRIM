# Sheet and impedance currents coupled to volume polarization

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota. One native worker and one BLAS thread. These reduced-priority jobs shared the host with a large factorization. Times are elapsed seconds including meshing and the solve. Peak MiB includes earlier cases in each invocation. All meshes request a minimum of 110 at standard quadrature order. These are controlled resolution experiments. The default minimum and volume grid are finer.

Use spheres of outer radius 0.1 m. Force the volume method with diagonal tensors proportional to the identity and an explicit grid. Compare with the independent radial matching calculation in [embedded.py](../checks/embedded.py). An embedded sheet at radius 0.06 m has material on both sides. A film at 0.1 m has air outside. The opaque wall at 0.06 m excludes the core. Each entry includes VV and HH at 15 degrees elevation and azimuths starting at 12 degrees, in steps of 35 degrees. The co-polar reference is constant in each row. Cross-polar truth is zero. Report its largest absolute error in meters. Relative complex errors use peak field magnitude. The residual is the largest relative linear residual.

| Set | GHz | εᵣ | μᵣ | Surface Ω |
|:---|---:|:---|:---|:---|
| Ordinary | 0.53 | (1.7-0.03j) | 1.1 | (80+30j) |
| Unshielded | 0.55 | (3.8+0j) | (1.28+0j) | 0j |
| Shielded | 0.55 | (3.8+0j) | (1.28+0j) | 0j |
| Inductive | 0.68 | (2.35-0.08j) | (1.15-0.04j) | 270j |
| Absorber | 0.7 | (5.3-0.52j) | (1.18-0.2j) | (300+25j) |

## Field comparisons

Unshielded retains polarization behind a perfect sheet. Shielded removes it and uses the ordinary exterior solver when the entire dielectric is hidden. Cells reports the requested grid. A shielded film does not require volume cells. The inductive and absorber pilots include cases now refused. The test harness can reproduce the discarded calculations on these fixed spheres.

| Set | Geometry | Cells | Samples | s | MiB | Within 1 dB | >3 dB | Worst dB | Complex / peak | Cross m | Residual |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Ordinary | embedded | 6 | 6 | 3.80 | 92.3 | 100.0% | 0 | 0.7285 | 0.1665 | 1.777e-05 | 1.82e-07 |
| Ordinary | film | 6 | 6 | 9.93 | 143.5 | 100.0% | 0 | 0.0074 | 0.002831 | 6.964e-06 | 1.18e-07 |
| Ordinary | opaque | 6 | 6 | 19.16 | 143.5 | 100.0% | 0 | 0.4172 | 0.07894 | 4.356e-05 | 1.89e-07 |
| Ordinary | embedded | 10 | 6 | 14.16 | 210.6 | 100.0% | 0 | 0.3551 | 0.09311 | 2.067e-05 | 5.26e-08 |
| Ordinary | film | 10 | 6 | 100.62 | 465.3 | 100.0% | 0 | 0.0054 | 0.00387 | 2.875e-06 | 1.01e-07 |
| Ordinary | opaque | 10 | 6 | 48.18 | 465.3 | 100.0% | 0 | 0.0693 | 0.009009 | 8.939e-05 | 1.75e-07 |
| Unshielded | embedded | 8 | 4 | 21.98 | 139.1 | 25.0% | 0 | 1.5939 | 0.4584 | 0.007887 | 1.99e-07 |
| Unshielded | film | 8 | — | 25.68 | 246.8 | — | — | refused | — | — | — |
| Unshielded | opaque | 8 | 4 | 6.54 | 246.8 | 100.0% | 0 | 0.3473 | 0.09006 | 0.0001416 | 1.75e-07 |
| Shielded | embedded | 8 | 4 | 10.65 | 146.1 | 100.0% | 0 | 0.3473 | 0.09006 | 0.0001416 | 1.75e-07 |
| Shielded | film | 8 | 4 | 1.85 | 146.1 | 100.0% | 0 | 0.0338 | 0.004563 | 9.036e-05 | 1.17e-15 |
| Shielded | opaque | 8 | 4 | 17.82 | 148.9 | 100.0% | 0 | 0.3473 | 0.09006 | 0.0001416 | 1.75e-07 |
| Inductive | embedded | 8 | 4 | 11.12 | 139.2 | 0.0% | 4 | 30.9560 | 35.39 | 0.005204 | 1.98e-07 |
| Inductive | film | 8 | 4 | 41.79 | 247.0 | 100.0% | 0 | 0.7615 | 0.1809 | 0.004079 | 1.98e-07 |
| Inductive | opaque | 8 | 4 | 10.48 | 247.0 | 0.0% | 0 | 1.1866 | 0.4883 | 0.0002445 | 1.65e-07 |
| Inductive | embedded | 12 | 4 | 65.63 | 314.6 | 0.0% | 4 | 19.7825 | 8.85 | 0.001589 | 1.95e-07 |
| Absorber | embedded | 8 | — | 2.23 | 69.2 | — | — | refused | — | — | — |
| Absorber | film | 8 | — | 1.06 | 70.3 | — | — | refused | — | — | — |
| Absorber | opaque | 8 | — | 3.63 | 74.3 | — | — | refused | — | — | — |
| Absorber | embedded | 10 | 4 | 82.29 | 210.7 | 0.0% | 4 | 11.2991 | 0.7536 | 0.0006249 | 1.98e-07 |
| Absorber | film | 10 | 4 | 135.55 | 465.2 | 100.0% | 0 | 0.5460 | 0.06923 | 0.0002077 | 1.96e-07 |
| Absorber | opaque | 10 | 4 | 219.53 | 465.2 | 25.0% | 0 | 1.3426 | 0.2408 | 0.0004021 | 2e-07 |
| Absorber | embedded | 16 | 2 | 360.34 | 758.8 | 0.0% | 1 | 3.0256 | 0.3284 | 0.0003862 | 1.94e-07 |

- Unshielded, embedded, 8 cells. Largest signed error -1.5939 dB at 47 degrees VV.
- Unshielded, film, 8 cells. Polarization iteration failed to converge. Relative residual 0.0731.
- Inductive, embedded, 8 cells. Largest signed error +30.9560 dB at 47 degrees HH.
- Inductive, opaque, 8 cells. Largest signed error -1.1866 dB at 47 degrees HH.
- Inductive, embedded, 12 cells. Largest signed error +19.7825 dB at 47 degrees HH.
- Absorber, embedded, 8 cells. Only 6.79 cells per internal wavelength. Increase volume_cells.
- Absorber, film, 8 cells. Only 6.79 cells per internal wavelength. Increase volume_cells.
- Absorber, opaque, 8 cells. Only 6.79 cells per internal wavelength. Increase volume_cells.
- Absorber, embedded, 10 cells. Largest signed error -11.2991 dB at 12 degrees VV.
- Absorber, opaque, 10 cells. Largest signed error -1.3426 dB at 47 degrees VV.
- Absorber, embedded, 16 cells. Largest signed error -3.0256 dB at 12 degrees VV.

## Cut-cell jump trial

Consider a planar current sheet crossing a cell. If a fraction f is on the plus side, the bilinear variance of a piecewise constant field is f(1−f) times the square of its jump. For uniform f the mean factor a is 1/6. Approximate the missing short-range interaction by adding the following term to the electric boundary matrix.

```text
j a d [ k (μᵣ−1) L + (1−1/εᵣ) S / k ]
```

Here d is the cell side, k the air wavenumber, L the mass matrix and S the integrated product of surface divergences. The magnetic step is transverse. The normal electric term includes longitudinal depolarization. This is a local approximation in the spherical control, with a constant host. It ignores variation within each side and the exact orientation of the sheet relative to the grid. Test against a = 0 in the same direction on the same mesh.

| GHz | Cells | a | s | MiB | Worst dB | Complex / peak | Cross m | Iterations |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.53 | 6 | 0 | 4.48 | 94.7 | 0.6969 | 0.1656 | 1.67e-05 | 10 |
| 0.53 | 6 | 0.1667 | 8.39 | 96.0 | 0.5504 | 0.06646 | 9.987e-05 | 16 |
| 0.53 | 6 | 0.08333 | 11.75 | 96.0 | 0.3465 | 0.06777 | 3.418e-05 | 40 |
| 0.53 | 6 | 0.25 | 3.52 | 96.0 | 0.0576 | 0.07238 | 3.359e-05 | 16 |
| 0.68 | 8 | 0 | 14.29 | 145.5 | 24.2777 | 15.95 | 0.005204 | 64 |
| 0.68 | 8 | 0.1667 | 19.21 | 145.5 | refused | — | — | Polarization iteration failed to converge. Relative residual 2.81e-06 |
| 0.68 | 8 | 0.08333 | 19.58 | 145.5 | 13.9698 | 5.966 | 0.0002818 | 204 |
| 0.68 | 8 | 0.25 | 15.08 | 145.5 | 0.6046 | 1.441 | 3.891e-05 | 131 |
| 0.7 | 10 | 0 | 27.18 | 221.7 | 11.2991 | 0.7536 | 0.0006249 | 88 |
| 0.7 | 10 | 0.1667 | 22.10 | 221.7 | 0.3880 | 0.3274 | 0.0001234 | 52 |
| 0.7 | 10 | 0.08333 | 89.60 | 221.8 | 5.6903 | 0.513 | 0.0002685 | 48 |
| 0.7 | 10 | 0.25 | 58.93 | 221.8 | 0.4276 | 0.2574 | 0.0001168 | 54 |

## Decisions

Keep the closed PEC reduction and refuse strong reactive or high-contrast volume combinations with an embedded sheet. At sixteen cells one absorber sample was still outside the 3 dB tolerance. Use the homogeneous boundary equations for scalar constant media. Keep the local jump correction out of the solver. The best inductive magnitude at a = 0.25 missed by 0.605 dB while the complex error was 144.1% of the reference field. One coefficient caused a failure to converge. No setting worked across all the trial loads. The remaining volume results are experimental.

## Reproduce in tools/FULL_WAVE

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
nice -n 15 python -m checks.sheet_volumes --cells 6 >results/volumes_6.jsonl
nice -n 15 python -m checks.sheet_volumes --cells 10 >results/volumes_10.jsonl
nice -n 15 python -m checks.sheet_volumes --cells 8 --eps 3.8 --mu 1.28 --z 0 --ghz .55 --looks 2 --unshielded --pilot >results/volumes_lossless.jsonl
nice -n 15 python -m checks.sheet_volumes --cells 8 --eps 3.8 --mu 1.28 --z 0 --ghz .55 --looks 2 >results/volumes_shielded.jsonl
nice -n 15 python -m checks.sheet_volumes --cells 8 --eps 2.35-.08j --mu 1.15-.04j --z 270j --ghz .68 --looks 2 --pilot >results/volumes_reactive.jsonl
nice -n 15 python -m checks.sheet_volumes --cells 12 --eps 2.35-.08j --mu 1.15-.04j --z 270j --ghz .68 --looks 2 --kind embedded --pilot >results/volumes_reactive12.jsonl
nice -n 15 python -m checks.sheet_volumes --cells 8 --eps 5.3-0.52j --mu 1.18-0.2j --z 300+25j --ghz .7 --looks 2 >results/volumes_lossy.jsonl
nice -n 15 python -m checks.sheet_volumes --cells 10 --eps 5.3-0.52j --mu 1.18-0.2j --z 300+25j --ghz .7 --looks 2 --pilot >results/volumes_lossy10.jsonl
nice -n 15 python -m checks.sheet_volumes --cells 16 --eps 5.3-0.52j --mu 1.18-0.2j --z 300+25j --ghz .7 --looks 1 --kind embedded --pilot >results/volumes_lossy16.jsonl
nice -n 15 python -m checks.jump_cells >results/volumes_jump.jsonl
python -m checks.cell_report
python -m unittest checks.test_sheet_cells checks.test_hybrid checks.test_volume
```
