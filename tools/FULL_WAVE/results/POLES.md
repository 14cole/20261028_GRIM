# Material spectra near poles

Test the frequency interpolation check by itself, using exact series instead of a spatial mesh. For each law evaluate a uniform grid from ka = 0.8 to 11.2. Use 36 orders of the outgoing sphere solution. Check the monostatic complex amplitude for one linear polarization, identical to the other co-polarized amplitude by symmetry. The first three targets impose scalar surface impedance in ohms. The others are homogeneous spheres with the indicated relative ε and μ.

Linux x64 on AMD EPYC 9V74 80-Core Processor, 1 thread on a four-core quota. Each row uses a new process, including the complete reference and five sweeps. Wall is measured in seconds and memory is the process peak resident set. The table below reports the errors for every sweep.

| Law | Z or ε | μ | Loss scale | Samples | Tolerance | Wall s | MiB |
|:---|---:|---:|---:|---:|---:|---:|---:|
| opaque | 100+15j | – | 0.4952 | 4097 | 0.001 | 0.846 | 87.7 |
| hard | 1+320j | – | 0.003084 | 4097 | 0.001 | 0.796 | 87.5 |
| pole | 0.005+310j | – | 1.583e-05 | 4097 | 0.001 | 0.835 | 87.6 |
| resin | 2.96-0.0963j | 1+0j | 0.03253 | 4097 | 0.001 | 3.877 | 109.8 |
| magnetic | 2.1-0.031j | 1.2-0.01j | 0.0231 | 4097 | 0.001 | 4.051 | 110.0 |
| absorber | 17-0.353j | 3.33-1.72j | 0.5373 | 4097 | 0.001 | 5.110 | 109.9 |
| glass | 4-0.0008j | 1+0j | 0.0002 | 4097 | 0.001 | 4.618 | 109.6 |
| lossless | 7+0j | 1+0j | 0 | 4097 | 0.001 | 3.691 | 110.0 |
| dense | 12-0.002j | 1+0j | 0.0001667 | 4097 | 0.001 | 5.167 | 110.0 |
| moderate | 6-0.3j | 1+0j | 0.05 | 4097 | 0.001 | 5.042 | 110.0 |

## Partition strategies

Base partitions whenever Δka would exceed 2.4. Index divides this span by √|εμ| for the solid spheres. Each loss rule also limits Δf/f, relative to the lower endpoint, by the stated multiple of a loss scale. For bulk material use the sum of electric and magnetic loss tangents. For impedance use 2 Re(z)/(1 + |z|²) with z normalized to free-space impedance. These are heuristics. The linewidth of a particular resonance depends on its field distribution. All variants retain at most 512 samples per candidate interval.

Use the production degree check and independently solved intermediate samples. An interval too short for checks, or one that fails a check, costs direct evaluation at every requested frequency. Suppress all other alarms for this experiment. Omitted counts only direct evaluations that a successful interpolation would avoid. Hold is the largest relative discrepancy at a validation sample on an accepted interval. Actual is the maximum over the complete sweep using an amplitude floor of 10⁻⁴ of the peak. Count dB errors through and below −40 dB separately with a 10⁻¹⁵ numerical floor. Weak worst is zero when there are no weak samples.

| Law | Rule | Pass / fail bands | Omitted | Hold | Actual | ka at worst relative | >3 | Worst dB | Weak >3 | Weak dB | Check s |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| opaque | base | 8 / 0 | 3928 | 0.000134 | 0.000139 | 1.5668 | 0 | 0.001066 | 0 | 0 | 0.012 |
| opaque | index | 8 / 0 | 3928 | 0.000134 | 0.000139 | 1.5668 | 0 | 0.001066 | 0 | 0 | 0.006 |
| opaque | loss4 | 8 / 0 | 3928 | 0.000134 | 0.000139 | 1.5668 | 0 | 0.001066 | 0 | 0 | 0.005 |
| opaque | loss8 | 8 / 0 | 3928 | 0.000134 | 0.000139 | 1.5668 | 0 | 0.001066 | 0 | 0 | 0.008 |
| opaque | loss16 | 8 / 0 | 3928 | 0.000134 | 0.000139 | 1.5668 | 0 | 0.001066 | 0 | 0 | 0.008 |
| hard | base | 0 / 8 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.008 |
| hard | index | 0 / 8 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.010 |
| hard | loss4 | 54 / 2 | 1080 | 0.000106 | 0.000107 | 11.086 | 0 | 0.0006861 | 0 | 0 | 0.030 |
| hard | loss8 | 47 / 9 | 1589 | 8.16e-05 | 8.18e-05 | 8.2293 | 0 | 0.0007072 | 0 | 2.717e-08 | 0.030 |
| hard | loss16 | 32 / 10 | 1606 | 0.000109 | 0.00011 | 4.3547 | 0 | 0.000669 | 0 | 1.235e-05 | 0.026 |
| pole | base | 0 / 8 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.007 |
| pole | index | 0 / 8 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.006 |
| pole | loss4 | 0 / 0 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.026 |
| pole | loss8 | 0 / 0 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.031 |
| pole | loss16 | 0 / 0 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.027 |
| resin | base | 0 / 8 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.007 |
| resin | index | 0 / 8 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.006 |
| resin | loss4 | 13 / 9 | 1035 | 0.000215 | 0.000214 | 4.832 | 0 | 0.001833 | 0 | 0 | 0.012 |
| resin | loss8 | 4 / 9 | 399 | 2.97e-06 | 2.98e-06 | 1.6684 | 0 | 2.127e-05 | 0 | 0 | 0.009 |
| resin | loss16 | 1 / 9 | 144 | 4.03e-09 | 4.03e-09 | 1.0412 | 0 | 3.43e-09 | 0 | 0 | 0.006 |
| magnetic | base | 0 / 8 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.009 |
| magnetic | index | 0 / 8 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.005 |
| magnetic | loss4 | 22 / 8 | 1491 | 2.58e-05 | 2.58e-05 | 5.9721 | 0 | 0.0002025 | 0 | 0 | 0.013 |
| magnetic | loss8 | 9 / 7 | 961 | 6.56e-05 | 6.57e-05 | 3.4686 | 0 | 0.0005371 | 0 | 0 | 0.008 |
| magnetic | loss16 | 3 / 8 | 433 | 5.6e-06 | 5.59e-06 | 1.6531 | 0 | 3.367e-05 | 0 | 0 | 0.009 |
| absorber | base | 7 / 1 | 3437 | 0.000105 | 0.000105 | 2.651 | 0 | 0.000866 | 0 | 0 | 0.011 |
| absorber | index | 35 / 0 | 3364 | 3.27e-06 | 3.25e-06 | 0.88379 | 0 | 2.519e-05 | 0 | 0 | 0.016 |
| absorber | loss4 | 35 / 0 | 3364 | 3.27e-06 | 3.25e-06 | 0.88379 | 0 | 2.519e-05 | 0 | 0 | 0.016 |
| absorber | loss8 | 35 / 0 | 3364 | 3.27e-06 | 3.25e-06 | 0.88379 | 0 | 2.519e-05 | 0 | 0 | 0.015 |
| absorber | loss16 | 35 / 0 | 3364 | 3.27e-06 | 3.25e-06 | 0.88379 | 0 | 2.519e-05 | 0 | 0 | 0.020 |
| glass | base | 0 / 8 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.024 |
| glass | index | 0 / 9 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.021 |
| glass | loss4 | 0 / 0 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.054 |
| glass | loss8 | 0 / 0 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.010 |
| glass | loss16 | 0 / 0 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.006 |
| lossless | base | 0 / 8 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.007 |
| lossless | index | 0 / 12 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.006 |
| lossless | loss4 | 0 / 0 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.035 |
| lossless | loss8 | 0 / 0 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.023 |
| lossless | loss16 | 0 / 0 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.031 |
| dense | base | 0 / 8 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.009 |
| dense | index | 0 / 15 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.011 |
| dense | loss4 | 0 / 0 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.018 |
| dense | loss8 | 0 / 0 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.011 |
| dense | loss16 | 0 / 0 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.008 |
| moderate | base | 0 / 8 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.014 |
| moderate | index | 1 / 10 | 216 | 0.000179 | 0.000179 | 11.035 | 0 | 0.0008235 | 0 | 0 | 0.008 |
| moderate | loss4 | 5 / 12 | 366 | 3.21e-05 | 2.99e-05 | 1.1707 | 0 | 0.0001745 | 0 | 0 | 0.015 |
| moderate | loss8 | 2 / 11 | 195 | 4.13e-05 | 4.53e-05 | 1.1021 | 0 | 0.0002749 | 0 | 0 | 0.010 |
| moderate | loss16 | 0 / 11 | 0 | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0.009 |

## Reproduce

Run from tools/FULL_WAVE with Bash. The last step only needs the saved results.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(
  python -m checks.band_poles opaque --n 4097 --tolerance 0.001 || exit
  python -m checks.band_poles hard --n 4097 --tolerance 0.001 || exit
  python -m checks.band_poles pole --n 4097 --tolerance 0.001 || exit
  python -m checks.band_poles resin --n 4097 --tolerance 0.001 || exit
  python -m checks.band_poles magnetic --n 4097 --tolerance 0.001 || exit
  python -m checks.band_poles absorber --n 4097 --tolerance 0.001 || exit
  python -m checks.band_poles glass --n 4097 --tolerance 0.001 || exit
  python -m checks.band_poles lossless --n 4097 --tolerance 0.001 || exit
  python -m checks.band_poles dense --n 4097 --tolerance 0.001 || exit
  python -m checks.band_poles moderate --n 4097 --tolerance 0.001 || exit
) >results/band_poles.jsonl
python -m checks.pole_report results/band_poles.jsonl
~~~
