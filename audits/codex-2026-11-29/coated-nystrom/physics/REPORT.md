# Independent field identities and energy balance

The tests use the Cauchy data returned by the prototype. They recompute integrals using 24 Gauss points per panel after polynomial interpolation of each trace to those points. There are eight distinct incident directions and 360 observation directions. The tests check the physical fields between solver nodes without using GHOST as their reference.

For the air-side data, integrating the total outer-boundary field and normal derivative with Green's identity must reproduce the known incident plane wave at any point inside the excluded obstacle. We check three interior points. For the homogeneous coating, its oriented outer and core boundary integrals must cancel at every point outside the shell domain. We evaluate at three core points and three points beyond the outer boundary. Reversing the core sign supplies a negative control. Both identities use dimensional traces, the material-scaled normal derivative in the coating, the air or material wavenumber as appropriate, and the complex outgoing fundamental solution.

The integrated far field provides another check. In GHOST's bare-amplitude convention the normalized scattered power is the mean of |B|² over a full circle divided by four. Extinction is the imaginary part of the complex forward amplitude. In the monostatic input convention the forward direction is 180° away from the specified source angle. The inferred absorption agrees with the independently integrated imaginary part of the product of the conjugate total field and normal derivative at the outside of the lossy shell. The reported energy error is normalized by peak extinction across the eight source directions. It checks a global balance, which alone cannot determine pointwise accuracy.

| Polygon and refinement | Air identity error | Shell identity error | Energy discrepancy / peak extinction |
|---|---:|---:|---:|
| Asymmetric, order 4, no grading | 3.57e−4 | 2.47e−3 | 2.45e−5 |
| Asymmetric, order 6, depth 2 | 1.66e−6 | 2.62e−5 | 9.80e−8 |
| Asymmetric, order 6, depth 4 | 6.50e−8 | 1.35e−6 | 4.0e−9 |
| Narrow gap, order 4, no grading | 2.25e−4 | 2.60e−3 | 5.86e−5 |
| Narrow gap, order 6, depth 2 | 9.57e−7 | 2.30e−5 | 2.11e−7 |
| Narrow gap, order 6, depth 4 | 4.55e−7 | 1.18e−6 | 5.1e−8 |

Entries are maxima over both channels and all tested incident directions. Green identity errors are absolute field errors in units of the unit-amplitude incident wave. With the deliberately wrong core orientation, the refined shell identity errors were 3.54 and 4.35 for the asymmetric and narrow-gap fixtures. Both absorption estimates were positive for every tested angle and material configuration. The stored arrays allow independent recomputation of every maximum, power and projected field.

Run from physics/ after extracting the evidence. The script takes fixture name, collocation order, corner grading depth and output directory. The original controls used levels (4,0), (6,2), (6,4) on asymmetric and near_gap, and (4,0) on regular32.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python check_physics.py near_gap 6 4 rerun
```
