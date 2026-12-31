# Variable media near conductors

Linux x64, AMD EPYC 9V74 80-Core Processor, 1 thread. These cases ran while another job used the same CPU. The times reflect contention. Use isolated runs for planning. Each sweep or pilot runs in a fresh Python process, except that the three constitutive models reuse one setup and the two power cases share a process per mesh policy. MiB is the process high-water mark including reference work. Runtime dependencies are NumPy and SciPy. No external simulation package is needed.

## Scattering controls

At 0.57 GHz, use 6 azimuths at 24 degrees elevation, including a nonzero translation. Compare a metal sphere with air, dielectric or magnetic dielectric shells to the exact series. The last model uses nonoverlapping PEC and magnetic dielectric spheres with the independent vector spherical wave translation solution. The sphere comparison uses both co-polar channels. For the pair compare all four. The dB columns split the samples at 40 dB below the reference peak. The complex error is the largest absolute field difference divided by that peak. Times cover the solve. The JSON files include every miss over 1 dB and the maximum cross-polar field in meters.

| Method | Model | Cells | Surface / volume unknowns | s | MiB | Worst dB | Weaker dB | Over 3 dB, all | Complex error | Held inside |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| final | air | 6 | 456 / 504 | 4.69 | 103.5 | 0.161 | none | 0 | 0.01879 | 0.000231 |
| final | dielectric | 6 | 456 / 504 | 20.58 | 103.4 | 0.690 | none | 0 | 0.09735 | 0.00171 |
| final | magnetic | 6 | 456 / 1008 | 9.87 | 111.1 | 0.781 | none | 0 | 0.1221 | 0.00193 |
| final | separated | 6 | 456 / 1056 | 6.48 | 116.6 | 0.740 | 0.426 | 0 | 0.01457 | 0.000207 |
| final | air | 10 | 792 / 1920 | 8.80 | 179.1 | 0.074 | none | 0 | 0.008622 | 0.000157 |
| final | dielectric | 10 | 792 / 1920 | 18.07 | 179.2 | 0.479 | none | 0 | 0.09605 | 0.0145 |
| final | magnetic | 10 | 792 / 3840 | 23.42 | 225.5 | 0.459 | none | 0 | 0.09866 | 0.0157 |
| final | separated | 10 | 456 / 4176 | 6.72 | 143.1 | 0.566 | 0.426 | 0 | 0.01306 | 0.000232 |
| taps | air | 6 | 456 / 504 | 7.42 | 100.4 | 0.160 | none | 0 | 0.01875 | 0.000231 |
| taps | dielectric | 6 | 456 / 504 | 6.77 | 100.1 | 0.442 | none | 0 | 0.06531 | 0.139 |
| taps | magnetic | 6 | 456 / 1008 | 8.83 | 108.2 | 0.527 | none | 0 | 0.08715 | 0.156 |
| taps | separated | 6 | 456 / 1056 | 5.11 | 111.6 | 0.741 | 0.429 | 0 | 0.01454 | 0.000207 |
| taps | air | 10 | 456 / 1920 | 4.35 | 130.0 | 0.160 | none | 0 | 0.01875 | 0.000324 |
| taps | dielectric | 10 | 456 / 1920 | 6.39 | 129.9 | 0.281 | none | 0 | 0.05158 | 0.0767 |
| taps | magnetic | 10 | 456 / 3840 | 15.14 | 154.7 | 0.262 | none | 0 | 0.05005 | 0.0853 |
| taps | separated | 10 | 456 / 4176 | 16.22 | 140.0 | 0.567 | 0.429 | 0 | 0.01303 | 0.000232 |
| exterior | air | 6 | 456 / 504 | 4.84 | 100.5 | 0.161 | none | 0 | 0.01879 | 0.000231 |
| exterior | dielectric | 6 | 456 / 504 | 9.01 | 100.5 | 0.400 | none | 0 | 0.08405 | 0.00377 |
| exterior | magnetic | 6 | 456 / 1008 | 10.22 | 108.6 | 0.348 | none | 0 | 0.07474 | 0.00416 |
| exterior | separated | 6 | 456 / 1056 | 10.14 | 111.6 | 0.740 | 0.426 | 0 | 0.01457 | 0.000207 |
| exterior | air | 10 | 456 / 1920 | 13.13 | 132.9 | 0.161 | none | 0 | 0.01879 | 0.000324 |
| exterior | dielectric | 10 | 456 / 1920 | 22.55 | 132.9 | 3.407 | none | 6 | 0.3412 | 0.0276 |
| exterior | magnetic | 10 | 456 / 3840 | 32.33 | 157.4 | 3.735 | none | 6 | 0.3743 | 0.0292 |
| exterior | separated | 10 | 456 / 4176 | 36.25 | 143.0 | 0.566 | 0.426 | 0 | 0.01306 | 0.000232 |

## Discarded alternatives

These rows include the small magnetic shell at 0.52 GHz and the two swapped transmitter and receiver runs at 0.66 GHz for an anisotropic, graded block near a metal cube. Time covers all three runs. Reciprocity is the maximum discrepancy relative to peak. The shell error uses the sphere series, including its complex phase. The interior check measures the largest electric field relative to the incident field.

| Trial | s | MiB | Shell dB | Shell complex | Held inside | Reciprocity |
|:---|---:|---:|---:|---:|---:|---:|
| taps | 8.18 | 84.3 | 0.5639 | 0.0707 | 0.06832 | 0.001035 |
| stationary | 21.16 | 84.3 | 0.9220 | 0.1129 | 0.06436 | 1.308e-09 |
| matched | 20.67 | 83.8 | 0.9139 | 0.1118 | 0.002675 | 1.308e-09 |
| phase | 12.76 | 83.8 | 0.9230 | 0.1125 | 0.002694 | 1.308e-09 |
| exterior | 7.69 | 84.1 | 0.4549 | 0.0559 | 0.003684 | 1.308e-09 |
| slab | 5.28 | 84.2 | 0.8724 | 0.1067 | 0.002782 | 1.308e-09 |
| aligned | 5.01 | 95.5 | 0.7696 | 0.0948 | 0.001908 | 1.308e-09 |

Taps uses a one-sided least-squares fit. Stationary includes the transpose correction. Matched uses consistent volume sources at the interior points and the conductor. Phase also includes the cut-cell positions in the external plane waves. Exterior excludes metal from material mixing but omits the local static correction. Slab adds that correction. Aligned also bounds the spacing ratio and uses the production sampling order. See hybrid_ablation.jsonl for the individual 10-cell dielectric case. The exterior-only model looked better on the single coarse shell but gave large errors on the 10-cell comparison. A small solver residual cannot detect that failure.

## Same conductor, different cut-cell models

The 0.57 GHz dielectric shell at a single angle, against the series. Time is common setup plus one solve, excluding the other two solves. Each grid has a shared peak.

| Cells | Law | Setup s | Solve s | MiB | Iterations | Worst dB | Complex error |
|---:|:---|---:|---:|---:|---:|---:|---:|
| 10 | laminate | 6.52 | 0.38 | 131.8 | 17 | 0.1347 | 0.0280 |
| 10 | exterior | 6.52 | 0.88 | 131.8 | 44 | 3.3928 | 0.3405 |
| 10 | slab | 6.52 | 0.73 | 131.8 | 17 | 0.2170 | 0.0429 |
| 6 | laminate | 4.45 | 0.62 | 101.8 | 34 | 0.6481 | 0.0934 |
| 6 | exterior | 4.45 | 0.50 | 101.8 | 45 | 0.3998 | 0.0800 |
| 6 | slab | 4.45 | 0.47 | 101.8 | 35 | 0.5607 | 0.0805 |
| 8 | laminate | 5.46 | 0.48 | 117.6 | 11 | 0.3990 | 0.0590 |
| 8 | exterior | 5.46 | 0.27 | 117.6 | 12 | 0.2233 | 0.0486 |
| 8 | slab | 5.46 | 0.33 | 117.6 | 11 | 0.3407 | 0.0500 |
| 12 | laminate | 8.30 | 0.97 | 148.2 | 12 | 0.2172 | 0.0331 |
| 12 | exterior | 8.30 | 0.81 | 148.2 | 12 | 0.2208 | 0.0422 |
| 12 | slab | 8.30 | 1.03 | 148.2 | 11 | 0.1616 | 0.0241 |

## Wall resolution and sampling

Hold the six-cell magnetic shell fixed, using the single 0.52 GHz incidence of the stage comparison. Vary the target metal side h divided by the grid pitch d and the exterior quadrature order per axis. Shift is the enforced minimum sampling offset in cell widths, excluding fallback samples. Compare both co-polar channels to the series. A finer surface can make a fixed quadrature worse. The production rule enforces an upper bound on h/d at contact and raises the order as h/d falls.

| Wall unknowns | h/d | Rule | Order | Shift | s | MiB | Residual | Worst dB | Complex error |
|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|
| 228 | 1.072 | gauss | 2 | 0.00 | 2.64 | 83.3 | 1e-07 | 0.8724 | 0.1067 |
| 228 | 0.999 | gauss | 2 | 0.00 | 1.62 | 82.9 | 8.8e-08 | 0.9014 | 0.1097 |
| 336 | 0.875 | gauss | 2 | 0.00 | 1.77 | 94.6 | 1.27e-07 | 0.7684 | 0.0947 |
| 384 | 0.728 | gauss | 2 | 0.00 | 4.89 | 99.1 | 1.02e-07 | 0.7986 | 0.0978 |
| 480 | 0.573 | gauss | 2 | 0.00 | 3.83 | 108.7 | 1.35e-07 | 0.6410 | 0.0803 |
| 900 | 0.460 | gauss | 2 | 0.00 | 12.17 | 161.7 | 1.96e-07 | 4.0964 | 0.9189 |
| 900 | 0.460 | gauss | 2 | 0.16 | 8.75 | 164.2 | 4.06e-08 | 0.8712 | 0.1076 |
| 900 | 0.460 | midpoint | 2 | 0.00 | 7.27 | 164.3 | 1.72e-07 | 1.9327 | 0.2206 |
| 900 | 0.460 | gauss | 3 | 0.00 | 11.96 | 165.8 | 1.21e-07 | 0.6121 | 0.0765 |
| 900 | 0.460 | midpoint | 3 | 0.00 | 10.06 | 165.8 | 5.55e-08 | 0.6909 | 0.0862 |
| 900 | 0.460 | gauss | 4 | 0.00 | 20.45 | 164.1 | 6.52e-08 | 0.7230 | 0.0900 |

## Conservation and passivity

The optical theorem uses forward extinction and an angular integral over the sphere. In the lossless case the violation is the greatest absolute fractional imbalance. In the lossy case it measures only negative inferred absorption. The two absorption columns give signed fractions of extinction. This integral check cannot certify a weak scattering direction or replace a reference solution.

| Contact policy | Model | Unknowns | s | MiB | H | V | Violation | Linear residual |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|
| initial | coupled | 1776 | 2.72 | 110.4 | 9.2682e-06 | 1.5676e-05 | 1.568e-05 | 7.473e-08 |
| initial | coupled_loss | 1776 | 3.39 | 113.8 | 0.029812 | 0.030925 | 0 | 8.044e-08 |
| aligned | coupled | 2928 | 15.08 | 289.4 | 5.3913e-06 | 1.1129e-05 | 1.113e-05 | 1.866e-07 |
| aligned | coupled_loss | 2928 | 15.81 | 289.8 | 0.029228 | 0.030299 | 0 | 1.985e-07 |

## Repeat

Run in tools/FULL_WAVE from a writable checkout. The suite selects one BLAS thread in each child. Use --only followed by group names to update selected JSON lines. The default runs all groups.

    python -m checks.hybrid_suite
    python -m checks.hybrid_report
