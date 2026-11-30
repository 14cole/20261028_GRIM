# Physical check against a smooth conducting cylinder

A 5 GHz plane wave illuminates a two-dimensional, perfectly conducting circular cylinder in free space. Its radius is 32.5 mm and its center is displaced by (+11, −7) mm. GHOST reads literal, clockwise, inscribed polygons with 96 or 192 sides. Both runs use shipped Standard Automatic, the native quality gates and 180 distinct monostatic azimuths over the full circle. Each ran in a new Linux process on release source `cfd8b3f` with the pinned packages.

The separate cylindrical-wave calculation uses SciPy Bessel and Hankel functions and the boundary conditions on the exact circle. With GHOST's time convention exp(+iωt), define x = ka, with k = 2πf/c. The modal coefficient is −Jₙ(x)/Hₙ⁽²⁾(x) for the axial electric field (TM, HH). For the axial magnetic field (TE, VV), replace the numerator and denominator by their derivatives at x. The centered cylinder's bare complex backscatter is −4i times the sum of the modal coefficients weighted by (−1)ⁿ. For each observer unit direction d, multiply by exp(2ik d·c₀), where c₀ is the cylinder's center. This gives the complex field B in the exported convention. Its two-dimensional scattering width is |B|²/(4k) in meters. The comparison uses each field directly. Summing from −25 to 25 and from −40 to 40 gave identical values in double precision.

| Input sides | Accepted panels | Largest complex error, TE / TM | Largest width error, TE / TM |
| ---: | ---: | ---: | ---: |
| 96 | 144 | 0.2086% / 0.2458% | 0.03082% / 0.03431% |
| 192 | 288 | 0.05238% / 0.06146% | 0.00750% / 0.00846% |

Both jobs selected Dense with P1. On the finer input, the largest phase discrepancy was 0.03514° across both polarizations. The exact widths were 0.105766 m (TE) and 0.106154 m (TM). Complex error is the maximum absolute complex difference divided by the exact channel peak. The preselected acceptance criterion was 0.2% maximum complex difference on the finer input. Doubling literal sides brought both field errors down by about four. The discrepancy includes the difference between an inscribed polygon and a mathematical circle. This physical control covers a smooth PEC problem, while the mixed airfoil results supply a separate release regression check.

```sh
python check_circle.py /path/to/main 96 output-96
python check_circle.py /path/to/main 192 output-192
```

Each run generates the geometry, reads it from disk, runs the public certified solver, reopens the GRIM export and writes the analytic and numerical complex fields plus error metrics. The output directory must be new.
