# Worker pools in the rotational solve

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota, 4 BLAS and native threads. Each test starts a new process with the same 80-sided models and GHOST controls as [the independent comparison](COMPETE.md). Wall and CPU cover meshing and the solver. MiB is peak process RSS. Use 145 directions, both polarizations and the −40 dB joint co-polar reference floor. Weak samples have separate counts and maxima. [Computed complex fields](pool_fields.csv).

## Same mesh

The first two products of interest are the full residual on each Fourier mode and the interior continuation on that mode. Mixed uses NumPy for both, shared the same BLAS as SciPy LU. Independent NumPy and SciPy installations may load separate BLAS thread pools. These calls can compete for cores even in serial Python code. The trial changes only these products, keeping the complex double matrices and factorizations.

Report medians over both invocation orders. Factorization, substitution, residual and receive evaluation are elapsed stage times. The receive time includes the probe projection. Compare all four complex channels with the original standard mesh in COMPETE.

| Case | Method | Runs | Factor s | Solve s | Residual s | Receive s | Wall s | CPU s | Max MiB | Max ΔF / peak |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fin | mixed | 2 | 0.462 | 0.082 | 0.385 | 0.591 | 4.319 | 11.134 | 299.5 | 0 |
| fin | shared | 2 | 0.040 | 0.039 | 0.042 | 0.038 | 2.472 | 4.633 | 296.6 | 0 |
| duct | mixed | 2 | 0.795 | 0.374 | 0.742 | 1.139 | 4.968 | 16.657 | 294.1 | 0 |
| duct | shared | 2 | 0.100 | 0.061 | 0.093 | 0.058 | 2.168 | 5.558 | 295.0 | 0 |
| disk-loaded | mixed | 2 | 2.952 | 0.758 | 0.699 | 3.036 | 12.580 | 40.410 | 497.1 | 0 |
| disk-loaded | shared | 2 | 0.425 | 0.150 | 0.137 | 0.093 | 6.175 | 14.710 | 497.5 | 0 |
| disk-capacitive | mixed | 2 | 1.735 | 0.440 | 0.357 | 1.284 | 9.173 | 27.031 | 497.1 | 0 |
| disk-capacitive | shared | 2 | 0.508 | 0.139 | 0.112 | 0.072 | 5.753 | 13.227 | 496.4 | 0 |

Median wall time relative to shared products

* disk-capacitive with mixed products took 1.59× as long.
* disk-loaded with mixed products took 2.04× as long.
* duct with mixed products took 2.29× as long.
* fin with mixed products took 1.75× as long.

## All trials including alternate mesh targets

Labels starting with min change only the area-based minimum in standard mode with shared products. The true number of currents depends on the frequency, number of rings and the surface law. Lowering the requested minimum can trigger the coarse mesh warning. The residual column is the largest relative modal solve residual. Cross is maximum cross-polar magnitude in meters.

| Label | Currents | Wall s | CPU s | MiB | Residual | Within 1 dB | >3 | Worst dB | Weak >3 | Weak dB | ΔF / peak | Cross m |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fin-mixed | 15,360 | 4.960 | 13.795 | 299.5 | 3.7e-14 | 100.00% | 0 | 0.7567 | 2 | 3.192 | 0.002299 | 1.04e-05 |
| fin-shared | 15,360 | 2.259 | 4.282 | 292.2 | 3.7e-14 | 100.00% | 0 | 0.7567 | 2 | 3.192 | 0.002299 | 1.04e-05 |
| duct-mixed | 14,880 | 3.797 | 12.265 | 294.0 | 5.2e-15 | 100.00% | 0 | 0.6963 | 0 | 0 | 0.007609 | 2.28e-05 |
| duct-shared | 14,880 | 2.273 | 5.791 | 294.1 | 5.2e-15 | 100.00% | 0 | 0.6963 | 0 | 0 | 0.007609 | 2.28e-05 |
| disk-loaded-mixed | 30,720 | 13.385 | 43.383 | 497.1 | 4.4e-15 | 100.00% | 0 | 0.2188 | 0 | 0 | 0.001316 | 2.05e-05 |
| disk-loaded-shared | 30,720 | 7.131 | 17.265 | 497.5 | 4.4e-15 | 100.00% | 0 | 0.2188 | 0 | 0 | 0.001316 | 2.05e-05 |
| disk-capacitive-mixed | 30,720 | 10.475 | 30.955 | 496.2 | 3.4e-14 | 100.00% | 0 | 0.6721 | 0 | 2.341 | 0.00384 | 4.44e-06 |
| disk-capacitive-shared | 30,720 | 6.272 | 14.032 | 495.9 | 3.4e-14 | 100.00% | 0 | 0.6721 | 0 | 2.341 | 0.00384 | 4.44e-06 |
| disk-capacitive-shared-2 | 30,720 | 5.234 | 12.423 | 496.4 | 3.4e-14 | 100.00% | 0 | 0.6721 | 0 | 2.341 | 0.00384 | 4.44e-06 |
| disk-capacitive-mixed-2 | 30,720 | 7.870 | 23.108 | 497.1 | 3.4e-14 | 100.00% | 0 | 0.6721 | 0 | 2.341 | 0.00384 | 4.44e-06 |
| disk-loaded-shared-2 | 30,720 | 5.219 | 12.155 | 497.3 | 4.4e-15 | 100.00% | 0 | 0.2188 | 0 | 0 | 0.001316 | 2.05e-05 |
| disk-loaded-mixed-2 | 30,720 | 11.774 | 37.437 | 496.6 | 4.4e-15 | 100.00% | 0 | 0.2188 | 0 | 0 | 0.001316 | 2.05e-05 |
| duct-shared-2 | 14,880 | 2.063 | 5.325 | 295.0 | 5.2e-15 | 100.00% | 0 | 0.6963 | 0 | 0 | 0.007609 | 2.28e-05 |
| duct-mixed-2 | 14,880 | 6.139 | 21.049 | 294.1 | 5.2e-15 | 100.00% | 0 | 0.6963 | 0 | 0 | 0.007609 | 2.28e-05 |
| fin-shared-2 | 15,360 | 2.685 | 4.984 | 296.6 | 3.7e-14 | 100.00% | 0 | 0.7567 | 2 | 3.192 | 0.002299 | 1.04e-05 |
| fin-mixed-2 | 15,360 | 3.678 | 8.474 | 299.3 | 3.7e-14 | 100.00% | 0 | 0.7567 | 2 | 3.192 | 0.002299 | 1.04e-05 |
| fin-min500 | 3,840 | 0.878 | 1.587 | 115.6 | 2.8e-14 | 100.00% | 0 | 0.9262 | 6 | 4.743 | 0.003284 | 3.14e-05 |
| fin-min1000 | 4,800 | 1.419 | 2.771 | 135.4 | 2.9e-14 | 100.00% | 0 | 0.9158 | 4 | 4.3 | 0.002892 | 2.72e-05 |
| duct-min500 | 12,000 | 2.193 | 5.574 | 300.3 | 5.2e-15 | 100.00% | 0 | 0.931 | 0 | 0 | 0.009923 | 2.49e-05 |
| duct-min1000 | 12,000 | 1.772 | 4.401 | 299.8 | 5.2e-15 | 100.00% | 0 | 0.931 | 0 | 0 | 0.009923 | 2.49e-05 |
| washer-min500 | 6,000 | 1.059 | 2.805 | 152.4 | 2.2e-14 | 100.00% | 0 | 0.2419 | 0 | 0 | 0.004437 | 2.36e-05 |
| washer-min1000 | 7,680 | 1.090 | 2.488 | 178.6 | 2.9e-14 | 100.00% | 0 | 0.1968 | 0 | 0 | 0.003285 | 1.7e-05 |
| spool-min500 | 8,160 | 1.245 | 2.878 | 189.2 | 1.8e-14 | 100.00% | 0 | 0.4237 | 0 | 0 | 0.01537 | 3.78e-05 |
| spool-min1000 | 9,840 | 1.356 | 3.006 | 218.0 | 2.4e-14 | 100.00% | 0 | 0.3599 | 0 | 0 | 0.01337 | 2.96e-05 |
| skirt-min500 | 6,000 | 0.766 | 1.981 | 154.1 | 2.4e-14 | 100.00% | 0 | 0.8412 | 0 | 0 | 0.008869 | 4.18e-05 |
| skirt-min1000 | 7,680 | 0.838 | 2.033 | 183.8 | 2.3e-14 | 100.00% | 0 | 0.6791 | 0 | 0 | 0.006454 | 2.83e-05 |
| channel-min500 | 8,400 | 1.364 | 3.433 | 197.1 | 8.9e-15 | 100.00% | 0 | 0.448 | 0 | 0 | 0.02404 | 6.25e-05 |
| channel-min1000 | 9,600 | 1.286 | 3.168 | 208.9 | 9.6e-15 | 100.00% | 0 | 0.3703 | 0 | 0 | 0.02541 | 4.78e-05 |
| disk-loaded-min500 | 7,680 | 1.210 | 2.729 | 156.1 | 4.5e-15 | 100.00% | 0 | 0.4682 | 0 | 0 | 0.00204 | 6.15e-05 |
| disk-loaded-min1000 | 9,600 | 1.263 | 2.932 | 180.5 | 5.1e-15 | 100.00% | 0 | 0.3716 | 0 | 0 | 0.001957 | 5.3e-05 |
| disk-inductive-min500 | 7,680 | 1.039 | 2.266 | 153.4 | 1.3e-14 | 97.24% | 0 | 1.28 | 0 | 0 | 0.01576 | 5.47e-05 |
| disk-inductive-min1000 | 9,600 | 1.290 | 2.915 | 176.6 | 1.7e-14 | 97.24% | 0 | 1.229 | 0 | 0 | 0.01486 | 5.23e-05 |
| disk-capacitive-min500 | 7,680 | 1.627 | 4.135 | 150.7 | 4e-14 | 97.67% | 0 | 1.949 | 18 | 6.313 | 0.01444 | 1.61e-05 |
| disk-capacitive-min1000 | 9,600 | 1.298 | 3.028 | 174.3 | 3.1e-14 | 99.22% | 0 | 1.276 | 6 | 4.737 | 0.01011 | 1.28e-05 |
| spool-loaded-min500 | 16,320 | 2.201 | 6.235 | 262.8 | 3.4e-15 | 100.00% | 0 | 0.2427 | 0 | 0 | 0.00669 | 4.97e-05 |
| spool-loaded-min1000 | 19,680 | 2.622 | 7.412 | 303.7 | 5.9e-15 | 100.00% | 0 | 0.187 | 0 | 0 | 0.005641 | 4.31e-05 |
| skirt-loaded-min500 | 12,000 | 1.493 | 4.358 | 208.2 | 4.8e-15 | 100.00% | 0 | 0.2344 | 0 | 0 | 0.004095 | 1.54e-05 |
| skirt-loaded-min1000 | 15,360 | 2.153 | 5.853 | 243.2 | 7.2e-15 | 100.00% | 0 | 0.1529 | 0 | 0 | 0.003434 | 1.23e-05 |
| washer-inductive-min500 | 12,000 | 1.775 | 4.723 | 208.5 | 1.9e-14 | 100.00% | 0 | 0.677 | 0 | 0 | 0.05474 | 6.61e-05 |
| washer-inductive-min1000 | 15,360 | 2.171 | 5.958 | 248.5 | 2.3e-14 | 100.00% | 0 | 0.4717 | 0 | 0 | 0.05407 | 6.35e-05 |

## Alerts and refusals

* disk-capacitive-mixed — Surface waves may return from the rims. Check a finer mesh
* disk-capacitive-shared — Surface waves may return from the rims. Check a finer mesh
* disk-capacitive-shared-2 — Surface waves may return from the rims. Check a finer mesh
* disk-capacitive-mixed-2 — Surface waves may return from the rims. Check a finer mesh
* fin-min500 — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* washer-min500 — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes / Exterior fields fail to cancel inside the body (maximum 0.257 times the incident field). Check mesh resolution, resonances and material interfaces
* spool-min500 — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes / Exterior fields fail to cancel inside the body (maximum 0.327 times the incident field). Check mesh resolution, resonances and material interfaces
* spool-min1000 — Exterior fields fail to cancel inside the body (maximum 0.248 times the incident field). Check mesh resolution, resonances and material interfaces
* skirt-min500 — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* channel-min500 — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* disk-loaded-min500 — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* disk-inductive-min500 — Surface waves may return from the rims. Check a finer mesh / Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes / Exterior fields fail to cancel inside the body (maximum 0.297 times the incident field). Check mesh resolution, resonances and material interfaces
* disk-inductive-min1000 — Surface waves may return from the rims. Check a finer mesh / Exterior fields fail to cancel inside the body (maximum 0.251 times the incident field). Check mesh resolution, resonances and material interfaces
* disk-capacitive-min500 — Surface waves may return from the rims. Check a finer mesh / Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* disk-capacitive-min1000 — Surface waves may return from the rims. Check a finer mesh
* spool-loaded-min500 — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes / Exterior fields fail to cancel inside the body (maximum 0.238 times the incident field). Check mesh resolution, resonances and material interfaces
* skirt-loaded-min500 — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* washer-inductive-min500 — Surface waves may return from the rims. Check a finer mesh / Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes / Exterior fields fail to cancel inside the body (maximum 0.6 times the incident field). Check mesh resolution, resonances and material interfaces
* washer-inductive-min1000 — Surface waves may return from the rims. Check a finer mesh

## Reproduce

Use the original controls from COMPETE. The restore command reads the archived arrays. Run in tools/FULL_WAVE with Bash. The last command only needs the committed data.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -m checks.restore_rings
(
  python -m checks.cyclic_pool fin mixed mixed || exit
  python -m checks.cyclic_pool fin shared shared || exit
  python -m checks.cyclic_pool duct mixed mixed || exit
  python -m checks.cyclic_pool duct shared shared || exit
  python -m checks.cyclic_pool disk-loaded mixed mixed || exit
  python -m checks.cyclic_pool disk-loaded shared shared || exit
  python -m checks.cyclic_pool disk-capacitive mixed mixed || exit
  python -m checks.cyclic_pool disk-capacitive shared shared || exit
  python -m checks.cyclic_pool disk-capacitive shared shared-2 || exit
  python -m checks.cyclic_pool disk-capacitive mixed mixed-2 || exit
  python -m checks.cyclic_pool disk-loaded shared shared-2 || exit
  python -m checks.cyclic_pool disk-loaded mixed mixed-2 || exit
  python -m checks.cyclic_pool duct shared shared-2 || exit
  python -m checks.cyclic_pool duct mixed mixed-2 || exit
  python -m checks.cyclic_pool fin shared shared-2 || exit
  python -m checks.cyclic_pool fin mixed mixed-2 || exit
  python -m checks.cyclic_pool fin shared min500 --minimum 500 || exit
  python -m checks.cyclic_pool fin shared min1000 --minimum 1000 || exit
  python -m checks.cyclic_pool duct shared min500 --minimum 500 || exit
  python -m checks.cyclic_pool duct shared min1000 --minimum 1000 || exit
  python -m checks.cyclic_pool washer shared min500 --minimum 500 || exit
  python -m checks.cyclic_pool washer shared min1000 --minimum 1000 || exit
  python -m checks.cyclic_pool spool shared min500 --minimum 500 || exit
  python -m checks.cyclic_pool spool shared min1000 --minimum 1000 || exit
  python -m checks.cyclic_pool skirt shared min500 --minimum 500 || exit
  python -m checks.cyclic_pool skirt shared min1000 --minimum 1000 || exit
  python -m checks.cyclic_pool channel shared min500 --minimum 500 || exit
  python -m checks.cyclic_pool channel shared min1000 --minimum 1000 || exit
  python -m checks.cyclic_pool disk-loaded shared min500 --minimum 500 || exit
  python -m checks.cyclic_pool disk-loaded shared min1000 --minimum 1000 || exit
  python -m checks.cyclic_pool disk-inductive shared min500 --minimum 500 || exit
  python -m checks.cyclic_pool disk-inductive shared min1000 --minimum 1000 || exit
  python -m checks.cyclic_pool disk-capacitive shared min500 --minimum 500 || exit
  python -m checks.cyclic_pool disk-capacitive shared min1000 --minimum 1000 || exit
  python -m checks.cyclic_pool spool-loaded shared min500 --minimum 500 || exit
  python -m checks.cyclic_pool spool-loaded shared min1000 --minimum 1000 || exit
  python -m checks.cyclic_pool skirt-loaded shared min500 --minimum 500 || exit
  python -m checks.cyclic_pool skirt-loaded shared min1000 --minimum 1000 || exit
  python -m checks.cyclic_pool washer-inductive shared min500 --minimum 500 || exit
  python -m checks.cyclic_pool washer-inductive shared min1000 --minimum 1000 || exit
) >results/pool.jsonl
python -m checks.pool_report results/pool.jsonl --collect
python -m checks.pool_report results/pool.jsonl
~~~
