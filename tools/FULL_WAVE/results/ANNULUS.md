# An independent reference for the dielectric annulus

The meridian for this [held-out shape](BLIND.md) is an off-axis closed loop. GHOST rejected it. Preserve [that result](blind_control.jsonl) and keep the entire central hole. The independent computation models the smooth revolution of the prescribed polygonal section. The 3-D input has 80 planar sectors. The difference includes faceting.

## Auxiliary rings

In each homogeneous medium use its own outgoing Green function G = exp(−ikR)/R with the common 4π factor absorbed into the fitted amplitudes. For a point dipole p define N = pG + ∇(p·∇G)/k² and M = j∇G × p / k. If ζ is the medium impedance divided by η₀, the pairs (E, η₀H) = (N, M/ζ) and (M, −N/ζ) satisfy Maxwell’s equations away from the source. Distribute each dipole around a circle of radius a, along its azimuthal tangent p, weighted by exp(jmφ) dφ/(2π). The source derivative in p·∇G is −∂φG/a. Integration by parts replaces it by jmG/a. This removes the second spatial derivative.

Place rings inside the body to represent scattered fields and outside to represent transmitted fields. Use evenly spaced points offset from the sides and geometric sequences on each corner bisector. Enforce tangential E and H continuity by weighted least squares on the exact surface. Use Gauss points on graded subintervals, with the surface area factor. Separate all azimuthal orders. Scale each column to unit norm and use pivoted complete orthogonal factorization at a relative cutoff of 1e-11. No surface mesh or production field kernel enters this fit.

With both field and source off the axis let h be their meridian separation divided by the geometric mean radius. Use reflection about the observation meridian to integrate the circle on [0, π], via φ = h sinh(t asinh(π/h)), 0 ≤ t ≤ 1. This resolves the scale of a nearby ring. For incident and radiated plane waves use the Bessel expansion of exp(jkρ sin θ cos φ). Use evenness of the co-polar amplitudes to sum negative orders. Reflection makes the two meridian cross fields zero. Rotate both polarization bases back and restore the two-way translation phase for the prescribed receiver array.

## Independent Müller trace equation

A small last harmonic does not test errors in satisfying the interface conditions at lower orders. Use a second formulation with unknowns J = n × h and M = −n × E on the actual boundary, where h = η₀ H. Let R denote a left quarter turn in meridian and azimuth coordinates. For medium d let S_d be the vector single layer with kernel exp(−ik_d R₁₂)/(4π R₁₂) and K_d the tangential principal value of curl S_d. Let T_d = j k₀ μ_d (I + ∇∇·/k_d²) S_d. Use the same magnetic expression with μ_d replaced by ε_d. Subscripts 0 and i indicate air and the ring. The difference T = T₀ − εᵢ Tᵢ equals the corresponding magnetic difference weighted by μᵢ.

~~~text
[ T                                    K₀ − εᵢ Kᵢ + (1+εᵢ) R/2 ] [ J ]   [ Einc,t ]
[ −K₀ + μᵢ Kᵢ − (1+μᵢ) R/2             T                     ] [ M ] = [ hinc,t ]
~~~

Cancel the leading 1/R₁₂³ terms analytically in the difference. Evaluate the small-argument difference by series and use stable half-angle factors in each curl. Discretize both tangential components by polynomial interpolation through Gauss points on graded meridian intervals. Split each self interval around the observation node, mapping each half by a cubic substitution. Map adjacent intervals quadratically toward the shared end. Integrate around each circle on a stretched near arc and a regular outer arc. The two controls share incident coefficients and frame transformations. They have separate interactions, unknowns, linear solves and radiation integrals. See [the dipole method](../checks/ring_sources.py) and [the trace method](../checks/meridian_trace.py).

## Checks

First test spherical meridians of radius 0.052 m with the same material at 1.445 GHz. Compare to the exact transmission series in the same frame. Report co-polar dB errors and absolute cross leakage for this control. For the annulus include all four channels. Results through −40 dB and weaker samples are shown separately, relative to the joint peak. ΔF measures the largest complex change divided by that peak. Changing the number and locations of the auxiliary sources checks sensitivity. It does not establish the absolute error on the annulus.

| test | reference | band | ≤1 dB | >3 | worst dB | weak | >3 | weak dB | ΔF | cross m |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ball12 | series | 190 | 100.00% | 0 | 0.000303677 | 0 | 0 | 0 | 6.2005e-05 | 1.75e-07 |
| ball24 | series | 190 | 100.00% | 0 | 5.62286e-09 | 0 | 0 | 0 | 8.6426e-10 | 2.52e-12 |
| start | check | 370 | 79.46% | 4 | 5.30685 | 10 | 0 | 0.855577 | 0.021692 | – |
| middle | check | 370 | 99.73% | 0 | 1.12967 | 10 | 0 | 0.150883 | 0.0055156 | – |
| near | check | 370 | 100.00% | 0 | 0.856631 | 10 | 0 | 0.166185 | 0.0040401 | – |
| deep | check | 370 | 98.38% | 1 | 4.61193 | 10 | 0 | 0.481877 | 0.014414 | – |
| shifted | check | 370 | 99.46% | 0 | 2.65704 | 10 | 0 | 0.209497 | 0.010711 | – |
| edge | check | 370 | 5.68% | 327 | 28.1736 | 10 | 10 | 14.4494 | 0.94362 | – |
| tighter | check | 370 | 4.05% | 326 | 32.5868 | 10 | 10 | 21.1445 | 1.7126 | – |
| sphere | series | 190 | 100.00% | 0 | 3.4703e-05 | 0 | 0 | 0 | 6.9016e-06 | 2.06e-08 |
| smooth | series | 190 | 100.00% | 0 | 1.7235e-06 | 0 | 0 | 0 | 2.0409e-07 | 3.15e-10 |
| linear | check | 370 | 100.00% | 0 | 0.766113 | 10 | 0 | 0.112147 | 0.0031523 | – |
| quadratic | check | 370 | 100.00% | 0 | 0.167299 | 10 | 0 | 0.0289362 | 0.00075293 | – |
| corner | check | 370 | 100.00% | 0 | 0.0146807 | 10 | 0 | 0.0031639 | 7.5095e-05 | – |
| internal | check | 370 | 100.00% | 0 | 0.0147007 | 10 | 0 | 0.00316532 | 7.5111e-05 | – |
| graded | check | 370 | 100.00% | 0 | 0.00206281 | 10 | 0 | 0.000284569 | 8.9774e-06 | – |

Linux x64, AMD EPYC 9V74 80-Core Processor, one low-priority CPU worker per run on a shared four-core quota. Fresh process per case. Peak RSS in MiB. Depth is the number of samples per bisector or per sphere meridian. Side gives extra sources along each flat face. Step is the natural log distance ratio. Show last order, angular quadrature count, meridian test sites, system columns and minimum numerical rank. Fit gives the largest relative residual of the weighted boundary equations among the first three modes, including all directions and polarizations. Last m is the largest absolute far field in meters from the last retained order.

| test | depth | side | step | order | quad | sites | cols | rank | fit | last m | wall s | CPU s | MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ball12 | 12 | 0 | 0 | 8 | 56 | 36 | 48 | 48 | 0.0017 | 2.5e-12 | 0.104 | 0.084 | 71.8 |
| ball24 | 24 | 0 | 0 | 10 | 80 | 72 | 96 | 96 | 8.28e-06 | 1.35e-16 | 1.451 | 1.015 | 94.6 |
| start | 4 | 3 | 0.7 | 7 | 56 | 150 | 140 | 140 | 0.0411 | 7.72e-10 | 1.233 | 0.983 | 99.2 |
| middle | 7 | 5 | 0.7 | 8 | 72 | 240 | 240 | 240 | 0.0169 | 1.05e-11 | 23.593 | 5.294 | 130.6 |
| near | 11 | 7 | 0.7 | 9 | 96 | 360 | 360 | 360 | 0.0116 | 1.1e-13 | 85.811 | 19.176 | 255.3 |
| deep | 16 | 9 | 0.7 | 10 | 112 | 510 | 500 | 500 | 0.009 | 9.17e-16 | 138.252 | 37.141 | 375.2 |
| shifted | 18 | 11 | 0.57 | 11 | 144 | 570 | 580 | 578 | 0.00814 | 6.28e-18 | 195.092 | 52.071 | 535.2 |
| edge | 20 | 11 | 0.78 | 11 | 144 | 630 | 620 | 618 | 0.00506 | 6.32e-18 | 304.171 | 59.608 | 612.6 |
| tighter | 24 | 13 | 0.67 | 12 | 176 | 750 | 740 | 740 | 0.00339 | 3.56e-20 | 387.421 | 88.057 | 890.5 |

For the Müller method give intervals per line or sphere meridian, grading exponent, nodes per interval, last order, quadrature order on each close subinterval and each azimuthal arc, test sites, system columns and worst relative linear residual. The linear residual here measures a square system at its collocation points. The least squares fit above also measures representational error.

| test | intervals | grade | nodes | order | near | arc | sites | cols | residual | last m | wall s | CPU s | MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| sphere | 8 | 1 | 4 | 8 | 10 | 28 | 32 | 128 | 8.68e-16 | 2.5e-12 | 1.984 | 0.264 | 81.2 |
| smooth | 16 | 1 | 6 | 10 | 18 | 48 | 96 | 384 | 1.01e-15 | 1.35e-16 | 30.007 | 4.596 | 123.6 |
| linear | 2 | 1 | 4 | 8 | 10 | 28 | 40 | 160 | 6.75e-16 | 1.06e-11 | 1.561 | 0.560 | 85.9 |
| quadratic | 4 | 2 | 4 | 9 | 12 | 32 | 80 | 320 | 7.95e-16 | 1.1e-13 | 5.196 | 2.293 | 100.6 |
| corner | 6 | 3 | 5 | 10 | 15 | 40 | 150 | 600 | 8.72e-16 | 9.18e-16 | 33.139 | 8.202 | 155.4 |
| internal | 6 | 3 | 5 | 11 | 22 | 56 | 150 | 600 | 8.69e-16 | 6.29e-18 | 48.429 | 9.540 | 166.3 |
| graded | 8 | 4 | 6 | 11 | 20 | 48 | 240 | 960 | 9.2e-16 | 6.29e-18 | 94.957 | 21.381 | 327.7 |
| check | 10 | 4 | 7 | 12 | 22 | 54 | 350 | 1400 | 9.32e-16 | 3.6e-20 | 213.082 | 49.124 | 670.8 |

The [two controls](annulus_selected.jsonl) are graded and check. Generate the fine grid file before the separate 3-D test.

## Reproduce from tools/FULL_WAVE

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for case in ball12 ball24 start middle near deep shifted; do
  nice -n 19 python -m checks.annulus_control "$case" || exit
done >results/annulus_base.jsonl
for case in edge tighter; do
  nice -n 19 python -m checks.annulus_control "$case" || exit
done >results/annulus_extra.jsonl
for case in sphere smooth linear quadratic corner internal graded check; do
  nice -n 19 python -m checks.trace_control "$case" || exit
done >results/annulus_trace.jsonl
python -m checks.annulus_report --install --coarse graded --fine check results/annulus_base.jsonl results/annulus_extra.jsonl results/annulus_trace.jsonl
```
