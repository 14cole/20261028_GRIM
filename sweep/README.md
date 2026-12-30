# Item 11. Complex interpolation with independent frequency checks

**Keep the existing full sweep for this use.** The measured larger case beat 3× with excellent accuracy. The small case fell slightly short and a narrow resonance escaped both independent validation thresholds by a wide margin. This is a limitation of the proposed sampler. No production solver change was made.

| PEC radius and sides | Full to saved file, s | Interpolated to saved file, s | Speed ratio | Worst absolute dB vs full |
|---|---:|---:|---:|---:|
| 10 mm, 24 sides | 53.150 | 17.736 | 2.997× | 0.00000000135 |
| 480 mm, 96 sides | 316.534 | 88.502 | 3.577× | 0.0001844 |

The corresponding times through solving and merging were 35.662 and 13.284 s small, 298.700 and 85.133 s larger. Both checks passed without fallback. The largest error on the 96-sided drawing was at 0.903015075 GHz and 287.5° in VV, +0.0001844 dB on peak and 0.002123% complex error as a fraction of peak. Independent comparisons against the smooth PEC cylinder agreed within 0.002119 dB small and 0.000250 dB larger, including the geometry approximation. A 10% gain fault gave 0.82785 dB and failed. The larger circumference is about ten wavelengths at band center. The measured small speed ratio is slightly below 3 with insufficient repetition to establish a meaningful difference from 3.

## Timed setup

This Linux workspace has four CPUs of quota. A single benchmark driver ran full, trial, full, trial, with other numerical jobs off the machine. Each path starts a pool of four fresh processes. Every solved frequency uses one assembly and one BLAS thread. Timing begins before pool construction, includes input preparation, both polarizations, mesh comparisons, all solver checks, merge, interpolation and midpoint tests as applicable, then stops on return of the native .grim exporter. Python interpreter startup and initial driver imports precede the timer. The four exported files were opened and their complex grids copied to NPY before cleaning the temporary directory. Readback and the independent reference analysis are outside the timed runs. There is one observation per path, with no uncertainty interval for timing. No extrapolation to a specific PC.

Each file has 200 frequencies from 0.90 to 1.10 GHz inclusive and 721 look directions from 0 to 360 degrees inclusive in half-degree increments. The full computation solves all 200 with Automatic. The trial uses the same method for 26 training frequencies and 25 independent midpoint checks. The complex amplitude B is interpolated by a cubic spline separately for each look and polarization, never in dB. Width is computed from squared magnitude and the physical frequency. The file marks interpolation as uncertified and stores the actual diagnostics for the solved subset only. This means the export workloads differ. A rejected trial would run the full sweep next, at extra cost.

## How it can fail

The validation gate uses 0.25 dB and 0.002 of peak complex field down to 40 dB below each channel peak at each midpoint frequency. After the run the independent audit checks all 200 against 0.5 dB. On a centered cylinder every ideal look has the same magnitude, so this does not test weak angular sidelobes. The wider-band material examples are independent analytic truth, separate from the two GHOST timings. There is no wall-clock comparison of near-integral reuse.

The regular grid uses 11 radii, eight permittivities, two loss tangents and three bandwidths. Each row below has 176 two-channel sweeps. Of 528 trials, 252 passed the midpoint checks. No accepted regular-grid sweep missed the 0.5 dB gate.

| Span about 1 GHz | Accepted | Rejected | Rejected and missed 0.5 dB | Worst accepted dB | Worst before check dB |
|---|---:|---:|---:|---:|---:|
| 20% | 18 | 158 | 152 | 0.01103 | 36.971 |
| 2% | 77 | 99 | 76 | 0.19090 | 9.828 |
| 0.2% | 157 | 19 | 9 | 0.04852 | 10.543 |

For each azimuthal order n the regular interior radial field is J_n(s x), s = sqrt(epsilon), x = k R. Match value and scaled normal flux of J_n(x) plus outgoing H_n^(2)(x) times an unknown coefficient at the radius. The scaled interior derivative is s J'_n(s x) times either 1/epsilon (VV) or 1 (HH). Eliminating the interior amplitude gives model.py. The incident and outgoing phases each contribute i^n at backscatter. The code combines positive and negative orders and uses the same B normalization as the [independent translated cylinder](../chain/README.md). Cutoffs of 70 and 85 gave identical levels at the stored precision in the regular grid. The separately targeted experiment solves for a radial resonance at unsampled index 101. Its verification solves a scaled two-by-two system per order directly and sums additional orders.

## The missed resonance

Of 108 cases deliberately placing a partial-wave maximum at unsolved index 101, the checks accepted 20. Six of those missed 0.5 dB. This stress test gives no estimate of real-world incidence. The largest miss was at order 12, radius 0.23399354749282641 m, relative permittivity 10 and permeability 1, without loss. At 1.0001507537688443 GHz, trial HH |B| = 1.52788481 while the exact value is 6.47218547. This is −12.53921 dB on the angular peak, 123.605% peak complex error. Every angle gives the same level. The adjacent exact magnitudes are 1.46108 and 1.60483 at indices 100 and 102. Training never sees the maximum. The worst midpoint deviations were only 0.003083 dB and 0.06240% of peak. The responsible code is the experimental sampling pattern and spline in model.py and acceptance check in run.py, outside GRIM.

At the same radius and loss tangent 0.000001, 1.528364 versus 1.319859 still yielded +1.27398 dB on peak and 15.80% peak complex error. Five lossless cases and this one low-loss case were the only missed failures in this targeted population. Neither timing case has this resonance. A sharp frequency response may defeat any fixed spacing without an independent bandwidth bound.

The two-by-two boundary solve through order 45 agrees at the worst lossless case within 1.1e−11 dB of the 32-order direct formula. At that point the real Neumann-function contribution to the denominator vanishes and the corresponding lossless scattering coefficient has unit magnitude. The conductor series using signed orders agreed within 3.6e−15 relative and a unit-permittivity cylinder had zero field. See recheck.log. Neither visible midpoint agreement nor angular smoothness rules out a narrow peak.

## Reproduce

Run from bench with the root README environment. The first two checks read the saved fields and case tables. The others rerun the full benchmark and independent calculations. Use a separate copy when regenerating logs.

```sh
python sweep/audit.py
python sweep/recheck.py
bash sweep/bench.sh
python sweep/model.py
python sweep/resonance.py
```

The six-minute limit in bench.sh applies to each timed invocation. The pilots and the process-boundary test in preflight.py were excluded from all timing comparisons. See PLAN.md, bench.log, audit.log, stress.csv and alias.csv for the cases, selection and results.
