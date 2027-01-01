# First variations for facing material spheres

Change the radii by the same fraction while holding both centers fixed.
The gap changes too. Compare the reaction of each monostatic channel
with a differentiated independent vector spherical wave solution.
Also test two different proposals for correcting a faceted solve.
These are experiments. The production solver leaves all fields unchanged.

## Normal velocity

Take the air normal pointing out of the obstacle. For motion V along it,
apply reciprocity with the receiver illumination to the first-order
transmission data on the original interface. Integrating the two
tangential gradients by parts gives the jump in the bilinear normal
stress from [TRACTION](TRACTION.md). With J = n × h, M = −n × E,
h = η₀ H and the free-space wavenumber k,

~~~text
N = μ Jₐ·Jᵦ − ε Mₐ·Mᵦ − div Jₐ div Jᵦ/(k² ε) + div Mₐ div Mᵦ/(k² μ)
F′ᵦₐ = k² ∫ V [N_air − N_inside] dS / (4π).
~~~

A perfect conductor contributes the exterior terms in J. For nonzero
constant scalar impedance z = Z/η₀, let S be the surface gradient of n.
The linearized boundary error of the fields at fixed coordinates is

~~~text
E′ₜ − z n × h′ = −∇ₛ(V Eₙ) + z n × ∇ₛ(V hₙ)
               + z V (2S − tr(S) I) J + jk V (z² − 1) J.
~~~

Contract with jk Jᵦ/(4π) and integrate by parts. The curvature term
vanishes on a sphere. The remainder gives the exterior N including M.
This simplification cannot be transferred to a general impedance shape.
All products are unconjugated. Sample the normal velocity at twelve
points per triangle. Hold the solved currents fixed when evaluating
these moments. For the radius derivative take V = n·(x − center).

## Independent test of the derivative

AMD EPYC 9V74 80-Core Processor, Linux x64, one thread under competing load. All runs at 1.05 GHz.
The first number in each tag is the initial gap in mm. See [the pair
study](TRACTION.md) for the cuts. [Geometry and properties](../checks/gaps.py)
are identical for the current and multipole calculations. The reference
uses centered fractional differences of 2e−5 and 1e−5 with azimuthal
orders 11 and 14. Δ is maximum change over all directions and channels
divided by the peak of the latter. This tests step and bandwidth together.
It does not bound radial truncation error.

| Pair | Degree | Wall s | CPU s | Peak MiB | Peak derivative m | Δ |
|---|---:|---:|---:|---:|---:|---:|
| pec-12 | 48 | 4.409 | 3.523 | 85.2 | 0.13008 | 3.209e-09 |
| mixed-12 | 48 | 4.638 | 3.415 | 85.5 | 0.17905 | 8.286e-10 |
| bulk-12 | 48 | 5.834 | 4.522 | 85.4 | 0.082253 | 4.966e-09 |
| opaque-12 | 48 | 5.765 | 4.536 | 85.2 | 0.084197 | 5.257e-09 |
| pec-2 | 48 | 5.244 | 4.075 | 85.9 | 0.30425 | 2.047e-07 |
| mixed-2 | 48 | 6.101 | 4.853 | 85.0 | 0.19124 | 7.325e-09 |
| bulk-2 | 48 | 5.139 | 4.360 | 85.5 | 0.10569 | 4.013e-09 |
| opaque-2 | 48 | 5.821 | 4.650 | 85.3 | 0.33708 | 1.842e-07 |
| pec-0.25 | 96 | 19.389 | 15.231 | 123.6 | 1.7493 | 1.104e-05 |
| mixed-0.25 | 96 | 21.905 | 17.287 | 122.6 | 0.19465 | 3.016e-08 |
| bulk-0.25 | 96 | 25.490 | 20.339 | 122.0 | 0.11409 | 5.345e-09 |
| opaque-0.25 | 96 | 23.815 | 18.400 | 123.7 | 1.4049 | 1.329e-05 |

Solves include meshing, currents and motion integrals. Extra is elapsed
time inside the derivative callback. The heights are peak absolute
normal displacement to the nearest input triangle (surface) and to the
smooth sphere along the radius (smooth). Derivative error is scaled by
the reference derivative peak. These runs use purposely inexpensive grids.

| Pair and mesh | Currents | Wall s | CPU s | Peak MiB | Extra s | Surface mm | Smooth mm | Derivative error |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| pec-12-tiny | 504 | 6.728 | 5.403 | 85.8 | 0.304 | 2.0884 | 2.1123 | 0.05312 |
| mixed-12-tiny | 732 | 4.759 | 3.724 | 97.4 | 0.044 | 2.0884 | 2.1123 | 0.059168 |
| bulk-12-tiny | 1,008 | 7.977 | 5.754 | 97.4 | 0.277 | 2.0884 | 2.1123 | 0.08841 |
| opaque-12-tiny | 1,008 | 5.365 | 4.297 | 94.2 | 0.141 | 2.0884 | 2.1123 | 0.10127 |
| pec-2-tiny | 816 | 5.511 | 4.443 | 92.8 | 0.051 | 1.6187 | 1.6704 | 0.023833 |
| mixed-2-tiny | 1,224 | 9.201 | 7.343 | 99.8 | 0.090 | 1.6187 | 1.6704 | 0.043219 |
| bulk-2-tiny | 1,632 | 8.065 | 6.503 | 111.3 | 0.164 | 1.6187 | 1.6704 | 0.048431 |
| opaque-2-tiny | 1,632 | 4.317 | 3.100 | 110.2 | 0.234 | 1.6187 | 1.6704 | 0.032489 |
| pec-0.25-tiny | 1,008 | 5.742 | 4.550 | 96.6 | 0.050 | 1.0997 | 1.1401 | 0.18559 |
| mixed-0.25-tiny | 1,512 | 13.153 | 7.216 | 108.2 | 0.252 | 1.0997 | 1.1401 | 0.026193 |
| bulk-0.25-tiny | 2,016 | 11.111 | 7.776 | 128.0 | 0.119 | 1.0997 | 1.1401 | 0.033389 |
| opaque-0.25-tiny | 2,016 | 6.115 | 4.502 | 121.0 | 0.295 | 1.0997 | 1.1401 | 0.22575 |
| pec-12-mid | 1,338 | 4.007 | 3.375 | 105.1 | 0.228 | 0.56174 | 0.60226 | 0.021483 |
| mixed-12-mid | 2,022 | 9.220 | 7.262 | 121.7 | 0.373 | 0.56174 | 0.60226 | 0.0079501 |
| bulk-12-mid | 2,676 | 13.943 | 10.938 | 159.2 | 0.338 | 0.56174 | 0.60226 | 0.013767 |
| opaque-12-mid | 2,676 | 7.989 | 6.356 | 143.0 | 0.121 | 0.56174 | 0.60226 | 0.022987 |
| pec-2-mid | 1,434 | 3.215 | 2.612 | 107.7 | 0.111 | 0.861 | 0.89703 | 0.02004 |
| mixed-2-mid | 2,184 | 7.460 | 5.861 | 126.6 | 0.276 | 0.861 | 0.89703 | 0.010478 |
| bulk-2-mid | 2,868 | 17.501 | 14.163 | 150.0 | 0.520 | 0.861 | 0.89703 | 0.015901 |
| opaque-2-mid | 2,868 | 7.244 | 5.577 | 148.6 | 0.539 | 0.861 | 0.89703 | 0.022481 |
| pec-0.25-mid | 1,764 | 9.558 | 6.795 | 118.8 | 0.165 | 0.46562 | 0.51 | 0.17734 |
| mixed-0.25-mid | 2,664 | 11.405 | 9.010 | 143.1 | 0.207 | 0.46562 | 0.51 | 0.0096346 |
| bulk-0.25-mid | 3,528 | 17.321 | 11.404 | 185.8 | 0.218 | 0.46562 | 0.51 | 0.011756 |
| opaque-0.25-mid | 3,528 | 9.685 | 7.872 | 182.7 | 0.334 | 0.46562 | 0.51 | 0.20899 |

## Do first variations fix weak returns?

Field is unmodified. Surface and smooth each add one first variation to
that field. Smooth uses knowledge unavailable from general CAD. The
reference is always the smooth solution. Main covers returns through
40 dB down from the reference peak over all channels for one geometry.
Weak stops at 1e−12 of peak field. Below that report absolute leakage.
Saved and new count crossings of 3 dB relative to the raw calculation.
Complex is the worst absolute complex error divided by the reference
peak over **all** channels, repeated in the two bands for comparison.

| Grid | Band | Estimate | Samples | ≤1 dB % | >3 | Saved | New | Worst dB | Complex |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| tiny | main | field | 4724 | 97.4386 | 13 | 0 | 0 | 11.3254 | 0.0487945 |
| tiny | weak | field | 76 | 28.9474 | 16 | 0 | 0 | 6.92346 | 0.0487945 |
| tiny | main | surface | 4724 | 99.9577 | 0 | 13 | 0 | 1.75441 | 0.0179859 |
| tiny | weak | surface | 76 | 100.0000 | 0 | 16 | 0 | 0.52229 | 0.0179859 |
| tiny | main | smooth | 4724 | 100.0000 | 0 | 13 | 0 | 0.482567 | 0.00489347 |
| tiny | weak | smooth | 76 | 100.0000 | 0 | 16 | 0 | 0.506532 | 0.00489347 |
| mid | main | field | 4724 | 99.8730 | 0 | 0 | 0 | 1.86437 | 0.0187127 |
| mid | weak | field | 76 | 84.2105 | 4 | 0 | 0 | 3.2043 | 0.0187127 |
| mid | main | surface | 4724 | 99.9788 | 0 | 0 | 0 | 1.74445 | 0.0172385 |
| mid | weak | surface | 76 | 100.0000 | 0 | 4 | 0 | 0.105679 | 0.0172385 |
| mid | main | smooth | 4724 | 100.0000 | 0 | 0 | 0 | 0.1601 | 0.00264094 |
| mid | weak | smooth | 76 | 100.0000 | 0 | 4 | 0 | 0.0752976 | 0.00264094 |

## Individual controls

| Pair and mesh | Estimate | Main | ≤1 dB % | >3 | Worst dB | Weak | >3 | Worst weak dB | Complex | Leakage m |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| pec-12-tiny | field | 398 | 96.985 | 0 | 2.33 | 2 | 0 | 2.2343 | 0.04465 | 0 |
| pec-12-tiny | surface | 398 | 100.000 | 0 | 0.16265 | 2 | 0 | 0.078079 | 0.002461 | 0 |
| pec-12-tiny | smooth | 398 | 100.000 | 0 | 0.14843 | 2 | 0 | 0.095318 | 0.0018049 | 0 |
| mixed-12-tiny | field | 378 | 97.354 | 0 | 2.14 | 22 | 4 | 6.2604 | 0.046527 | 0 |
| mixed-12-tiny | surface | 378 | 100.000 | 0 | 0.13853 | 22 | 0 | 0.37104 | 0.0039052 | 0 |
| mixed-12-tiny | smooth | 378 | 100.000 | 0 | 0.11454 | 22 | 0 | 0.37102 | 0.0024932 | 0 |
| bulk-12-tiny | field | 394 | 99.239 | 0 | 1.3278 | 6 | 0 | 1.9536 | 0.048795 | 0 |
| bulk-12-tiny | surface | 394 | 100.000 | 0 | 0.21541 | 6 | 0 | 0.099318 | 0.0045899 | 0 |
| bulk-12-tiny | smooth | 394 | 100.000 | 0 | 0.14687 | 6 | 0 | 0.096702 | 0.003373 | 0 |
| opaque-12-tiny | field | 398 | 99.497 | 0 | 1.094 | 2 | 0 | 1.0595 | 0.02896 | 0 |
| opaque-12-tiny | surface | 398 | 100.000 | 0 | 0.22552 | 2 | 0 | 0.027904 | 0.0053517 | 0 |
| opaque-12-tiny | smooth | 398 | 100.000 | 0 | 0.22926 | 2 | 0 | 0.038103 | 0.00461 | 0 |
| pec-2-tiny | field | 400 | 91.750 | 11 | 11.325 | 0 | 0 | 0 | 0.043283 | 0 |
| pec-2-tiny | surface | 400 | 100.000 | 0 | 0.59169 | 0 | 0 | 0 | 0.003328 | 0 |
| pec-2-tiny | smooth | 400 | 100.000 | 0 | 0.38295 | 0 | 0 | 0 | 0.001724 | 0 |
| mixed-2-tiny | field | 382 | 95.812 | 0 | 2.8125 | 18 | 8 | 6.9235 | 0.036156 | 0 |
| mixed-2-tiny | surface | 382 | 100.000 | 0 | 0.15564 | 18 | 0 | 0.52229 | 0.0030462 | 0 |
| mixed-2-tiny | smooth | 382 | 100.000 | 0 | 0.12166 | 18 | 0 | 0.50653 | 0.0015919 | 0 |
| bulk-2-tiny | field | 396 | 97.980 | 0 | 2.2841 | 4 | 0 | 2.6427 | 0.036684 | 0 |
| bulk-2-tiny | surface | 396 | 100.000 | 0 | 0.49116 | 4 | 0 | 0.43089 | 0.0046813 | 0 |
| bulk-2-tiny | smooth | 396 | 100.000 | 0 | 0.48257 | 4 | 0 | 0.41839 | 0.0026134 | 0 |
| opaque-2-tiny | field | 400 | 96.000 | 2 | 3.195 | 0 | 0 | 0 | 0.025 | 0 |
| opaque-2-tiny | surface | 400 | 100.000 | 0 | 0.25763 | 0 | 0 | 0 | 0.0058053 | 0 |
| opaque-2-tiny | smooth | 400 | 100.000 | 0 | 0.37136 | 0 | 0 | 0 | 0.0048935 | 0 |
| pec-0.25-tiny | field | 400 | 97.750 | 0 | 2.8144 | 0 | 0 | 0 | 0.023955 | 0 |
| pec-0.25-tiny | surface | 400 | 100.000 | 0 | 0.5848 | 0 | 0 | 0 | 0.015109 | 0 |
| pec-0.25-tiny | smooth | 400 | 100.000 | 0 | 0.09995 | 0 | 0 | 0 | 0.0026844 | 0 |
| mixed-0.25-tiny | field | 382 | 99.476 | 0 | 1.3715 | 18 | 4 | 3.8867 | 0.022629 | 0 |
| mixed-0.25-tiny | surface | 382 | 100.000 | 0 | 0.09693 | 18 | 0 | 0.21162 | 0.0024855 | 0 |
| mixed-0.25-tiny | smooth | 382 | 100.000 | 0 | 0.058814 | 18 | 0 | 0.18406 | 0.00080803 | 0 |
| bulk-0.25-tiny | field | 396 | 99.495 | 0 | 1.6201 | 4 | 0 | 1.4951 | 0.022865 | 0 |
| bulk-0.25-tiny | surface | 396 | 100.000 | 0 | 0.25576 | 4 | 0 | 0.26075 | 0.0045081 | 0 |
| bulk-0.25-tiny | smooth | 396 | 100.000 | 0 | 0.27779 | 4 | 0 | 0.28398 | 0.0016059 | 0 |
| opaque-0.25-tiny | field | 400 | 98.000 | 0 | 2.8078 | 0 | 0 | 0 | 0.022129 | 0 |
| opaque-0.25-tiny | surface | 400 | 99.500 | 0 | 1.7544 | 0 | 0 | 0 | 0.017986 | 0 |
| opaque-0.25-tiny | smooth | 400 | 100.000 | 0 | 0.24157 | 0 | 0 | 0 | 0.0038078 | 0 |
| pec-12-mid | field | 398 | 100.000 | 0 | 0.27906 | 2 | 0 | 0.20582 | 0.0017042 | 0 |
| pec-12-mid | surface | 398 | 100.000 | 0 | 0.039102 | 2 | 0 | 0.017943 | 0.00086247 | 0 |
| pec-12-mid | smooth | 398 | 100.000 | 0 | 0.035169 | 2 | 0 | 0.0050059 | 0.00030684 | 0 |
| mixed-12-mid | field | 378 | 100.000 | 0 | 0.082149 | 22 | 0 | 0.098458 | 0.0017739 | 0 |
| mixed-12-mid | surface | 378 | 100.000 | 0 | 0.047629 | 22 | 0 | 0.06869 | 0.0018202 | 0 |
| mixed-12-mid | smooth | 378 | 100.000 | 0 | 0.020127 | 22 | 0 | 0.0682 | 0.00029896 | 0 |
| bulk-12-mid | field | 394 | 100.000 | 0 | 0.13449 | 6 | 0 | 0.14374 | 0.0043695 | 0 |
| bulk-12-mid | surface | 394 | 100.000 | 0 | 0.087229 | 6 | 0 | 0.037604 | 0.0026687 | 0 |
| bulk-12-mid | smooth | 394 | 100.000 | 0 | 0.024081 | 6 | 0 | 0.0069585 | 0.00051004 | 0 |
| opaque-12-mid | field | 398 | 100.000 | 0 | 0.18342 | 2 | 0 | 0.11387 | 0.0032597 | 0 |
| opaque-12-mid | surface | 398 | 100.000 | 0 | 0.075499 | 2 | 0 | 0.0027088 | 0.0021676 | 0 |
| opaque-12-mid | smooth | 398 | 100.000 | 0 | 0.028828 | 2 | 0 | 0.019705 | 0.0014267 | 0 |
| pec-2-mid | field | 400 | 99.000 | 0 | 1.2462 | 0 | 0 | 0 | 0.0049354 | 0 |
| pec-2-mid | surface | 400 | 100.000 | 0 | 0.18633 | 0 | 0 | 0 | 0.003127 | 0 |
| pec-2-mid | smooth | 400 | 100.000 | 0 | 0.030825 | 0 | 0 | 0 | 0.00068024 | 0 |
| mixed-2-mid | field | 382 | 100.000 | 0 | 0.80271 | 18 | 4 | 3.2043 | 0.0054583 | 0 |
| mixed-2-mid | surface | 382 | 100.000 | 0 | 0.052849 | 18 | 0 | 0.05644 | 0.0019762 | 0 |
| mixed-2-mid | smooth | 382 | 100.000 | 0 | 0.01442 | 18 | 0 | 0.026704 | 0.00032831 | 0 |
| bulk-2-mid | field | 396 | 100.000 | 0 | 0.8527 | 4 | 0 | 0.80054 | 0.0067749 | 0 |
| bulk-2-mid | surface | 396 | 100.000 | 0 | 0.078204 | 4 | 0 | 0.066768 | 0.0035418 | 0 |
| bulk-2-mid | smooth | 396 | 100.000 | 0 | 0.045731 | 4 | 0 | 0.041217 | 0.00069757 | 0 |
| opaque-2-mid | field | 400 | 100.000 | 0 | 0.55887 | 0 | 0 | 0 | 0.005719 | 0 |
| opaque-2-mid | surface | 400 | 100.000 | 0 | 0.20654 | 0 | 0 | 0 | 0.0051827 | 0 |
| opaque-2-mid | smooth | 400 | 100.000 | 0 | 0.031753 | 0 | 0 | 0 | 0.0014154 | 0 |
| pec-0.25-mid | field | 400 | 100.000 | 0 | 0.68623 | 0 | 0 | 0 | 0.014139 | 0 |
| pec-0.25-mid | surface | 400 | 100.000 | 0 | 0.65355 | 0 | 0 | 0 | 0.014631 | 0 |
| pec-0.25-mid | smooth | 400 | 100.000 | 0 | 0.15542 | 0 | 0 | 0 | 0.0022124 | 0 |
| mixed-0.25-mid | field | 382 | 100.000 | 0 | 0.33981 | 18 | 0 | 1.3145 | 0.0047739 | 0 |
| mixed-0.25-mid | surface | 382 | 100.000 | 0 | 0.060481 | 18 | 0 | 0.062295 | 0.001959 | 0 |
| mixed-0.25-mid | smooth | 382 | 100.000 | 0 | 0.021174 | 18 | 0 | 0.042322 | 0.00023695 | 0 |
| bulk-0.25-mid | field | 396 | 100.000 | 0 | 0.31742 | 4 | 0 | 0.28897 | 0.0055883 | 0 |
| bulk-0.25-mid | surface | 396 | 100.000 | 0 | 0.11356 | 4 | 0 | 0.10568 | 0.0036393 | 0 |
| bulk-0.25-mid | smooth | 396 | 100.000 | 0 | 0.084004 | 4 | 0 | 0.075298 | 0.00056384 | 0 |
| opaque-0.25-mid | field | 400 | 99.500 | 0 | 1.8644 | 0 | 0 | 0 | 0.018713 | 0 |
| opaque-0.25-mid | surface | 400 | 99.750 | 0 | 1.7445 | 0 | 0 | 0 | 0.017238 | 0 |
| opaque-0.25-mid | smooth | 400 | 100.000 | 0 | 0.1601 | 0 | 0 | 0 | 0.0026409 | 0 |

## Reproduction

[Multipole runs](radius_control.jsonl), [tiny](radius_tiny.jsonl),
[mid](radius_mid.jsonl), [all derivatives](radius_fields.npz),
[original fields](traction_pairs.npz) and [every look above 1 dB in
any test](radius_misses.csv). The report rechecks the derivative errors
and exact agreement with the original fields. Run `python -m checks.radius_report`
to read the stored grids. For fresh runs first prepare the reference
and traction pairs as in [TRACTION](TRACTION.md), then run

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for level in control tiny mid; do
  (
    for mm in 12 2 .25; do
      for kind in pec mixed bulk opaque; do
        nice -n 19 python -m checks.radius_motion "$kind" "$mm" "$level" || exit
      done
    done
  ) >"results/radius_${level}.jsonl" || exit
done
python -m checks.radius_report --collect
~~~
