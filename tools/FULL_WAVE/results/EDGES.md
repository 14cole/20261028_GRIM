# Rechecking every look on a finer finned-body mesh

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota. One BLAS thread and one native worker for the new sweeps. These ran alongside the large impedance test and other work, so the wall times are not a speed comparison. The two older rows use four threads. MiB is peak RSS per process. The geometry is the 100 inch assembly rocket at 1.5 GHz. Each of the 360 azimuths includes VV and HH at zero elevation. Use the joint reference peak to set the floor at −40 dB. The finer mesh is another numerical control and has its own error. This is a training geometry.

The common mesh in [ROCKET.md](ROCKET.md) used 19,428 currents. The new control uses 34,560, target spacing 0.103 wavelengths, grading 0.48, fine integration and hierarchical tolerance 5e−6. It took 484.33 s and 971.8 MiB with projected residual 4.2e-06. The maximum change from the common mesh was 1.358 dB including weak points.

## Effect of changing the reference

The column “Old worst” uses the common mesh through its own floor. Every other error column uses the new control. See [the full miss list](edge_misses.csv) for each sample with an absolute change over 1 dB, including the control level, signed difference and absolute complex error.

| Variant | Currents | Threads | Wall s | MiB | Old worst dB | Through floor | Within 1 dB | >3 dB | Worst dB | Weak >3 | Weak worst dB | Max ΔF / peak |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline | 11343 | 4 | 45.11 | 1300.7 | 5.381 | 716 | 92.18% | 9 | 12.251 | 0 | 2.950 | 0.01489 |
| Common | 19428 | 4 | 47.35 | 789.8 | − | 716 | 99.44% | 0 | 1.358 | 0 | 0.511 | 0.002944 |
| current | 10248 | 1 | 30.86 | 414.1 | 1.963 | 716 | 93.30% | 2 | 4.221 | 0 | 1.802 | 0.01071 |
| share | 10248 | 1 | 20.72 | 407.5 | 1.931 | 716 | 93.85% | 2 | 4.234 | 0 | 2.327 | 0.01009 |
| graded | 13464 | 1 | 28.54 | 596.3 | 2.488 | 716 | 95.53% | 4 | 3.518 | 0 | 1.411 | 0.009989 |
| size | 12264 | 1 | 25.47 | 522.6 | 1.170 | 716 | 98.60% | 0 | 2.643 | 0 | 1.372 | 0.006487 |
| balanced | 13644 | 1 | 38.09 | 608.7 | 2.489 | 716 | 98.32% | 0 | 2.309 | 2 | 3.602 | 0.005753 |
| finer | 15384 | 1 | 54.86 | 734.5 | 1.550 | 716 | 97.49% | 2 | 4.178 | 2 | 3.969 | 0.004526 |
| quadrature | 10248 | 1 | 70.18 | 408.1 | 2.145 | 716 | 93.30% | 2 | 4.293 | 0 | 1.896 | 0.01069 |
| tighter | 13644 | 1 | 107.09 | 608.6 | 2.446 | 716 | 98.32% | 0 | 2.210 | 2 | 3.493 | 0.005573 |
| face72 | 11568 | 1 | 47.33 | 484.2 | 1.617 | 716 | 97.49% | 2 | 3.545 | 2 | 4.352 | 0.007296 |
| face55 | 14508 | 1 | 93.27 | 675.4 | 1.201 | 716 | 99.16% | 0 | 2.977 | 0 | 1.916 | 0.005675 |
| rim42 | 12444 | 1 | 56.51 | 533.5 | 1.441 | 716 | 97.21% | 0 | 1.807 | 0 | 1.111 | 0.006401 |
| rim52 | 10956 | 1 | 35.15 | 447.9 | 1.303 | 716 | 97.77% | 2 | 4.295 | 0 | 1.366 | 0.007581 |
| face72s | 14760 | 1 | 94.31 | 691.2 | 1.439 | 716 | 98.60% | 0 | 2.510 | 2 | 3.061 | 0.007512 |
| rim42s | 14544 | 1 | 73.74 | 675.1 | 0.459 | 716 | 99.44% | 0 | 1.321 | 0 | 1.146 | 0.004358 |

The earlier standard mesh (current) has two HH errors over 3 dB at 246° and 294° that crossed into the scored band as the control changed. They had been in the weaker group. Simply tightening integration or increasing the density everywhere did not reliably resolve those returns. In this small trial rim42s gave the narrowest worst error among the variants that reached 99% within 1 dB on the new control. Check this choice at other frequencies and shapes before trusting it. The independent full-system residual did not flag all of these discretization errors.

## Trial definitions

Spacing is in air wavelengths and grading multiplies the target at feature lines. Use the standard integration rule unless marked fine. For the local trials look inward from each original panel centroid for opposed panels within 0.92 times the target. Require the outward normals to have dot product below −0.8. Use the indicated fraction of the bulk target on those faces or their crease edges. Let the local target grow by 0.45 times distance. Apply the smaller of this cap and the existing target. These trials retain the original symmetry, geometry fit, gap protection and current basis.

| Variant | Spacing | Grading | Magnetic share | Integration or local refinement |
|:---|---:|---:|---:|:---|
| Baseline | external | − | − | − |
| Common | .132 | .55 | 3% | fine |
| current | 0.175 | 0.65 | 3% | standard |
| share | 0.175 | 0.65 | 1% | standard |
| graded | 0.175 | 0.5 | 3% | standard |
| size | 0.16 | 0.65 | 3% | standard |
| balanced | 0.16 | 0.57 | 3% | standard |
| finer | 0.15 | 0.55 | 3% | standard |
| quadrature | 0.175 | 0.65 | 3% | fine |
| tighter | 0.16 | 0.57 | 3% | fine |
| face72 | 0.175 | .65 | 3% | faces × 0.72 |
| face55 | 0.175 | .65 | 3% | faces × 0.55 |
| rim42 | 0.175 | .65 | 3% | rims × 0.42 |
| rim52 | 0.175 | .65 | 3% | rims × 0.52 |
| face72s | 0.16 | .65 | 3% | faces × 0.72 |
| rim42s | 0.16 | .65 | 3% | rims × 0.42 |

## Reproduce from tools/FULL_WAVE

Use [the common comparison](ROCKET.md) to generate the baseline and common reference arrays. Run the new control before the local sizing trials.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
nice -n 15 python -m checks.edge_trial current share graded size balanced finer quadrature tighter control >results/edge_1.jsonl
for model in 'face72 faces .72' 'face55 faces .55' 'rim42 rims .42' 'rim52 rims .52' 'face72s faces .72 --spacing .16' 'rim42s rims .42 --spacing .16'; do
  nice -n 15 python -m checks.thin_trial $model || exit
done >results/thin_trial.jsonl
python -m checks.edge_report --score
```
