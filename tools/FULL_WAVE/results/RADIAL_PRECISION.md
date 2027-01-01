# Accuracy of the reference near a polarization zero

Use the [bistatic directions](LONG_WAVE.md) and the same four radar channels. The sphere has radius 0.1 m. Match the tangential traces of each spherical harmonic at all concentric interfaces. Evaluate Riccati–Bessel functions and their derivatives in extended decimal precision using mpmath 1.3.0 (BSD license, only needed to regenerate the coefficients). Form the exterior outgoing coefficient as a ratio of determinants. All interfaces use the same time and loss conventions as the solver. Round only the final coefficients to complex double.

## Material controls

| label | inner boundary | outer radius m | εᵣ | μᵣ |
|---|---|---:|---|---|
| solid | center | 0.1 | (2.25-0.08j) | (1.18-0.035j) |
| magnetic | center | 0.1 | 1.0 | (2.75-0.02j) |
| weak | center | 0.1 | (1.0001-1e-05j) | 1.0 |
| matched | center | 0.1 | (1.5-0.03j) | (1.5-0.03j) |
| strong | center | 0.1 | (6.4-0.09j) | (1.07-0.01j) |
| shell | PEC at 0.08 m | 0.1 | (2.25-0.08j) | (1.18-0.035j) |
| double | PEC at 0.08 m | 0.09 | (3-0.06j) | (1.4-0.04j) |
| double | 0.09 m | 0.1 | (2.25-0.08j) | (1.18-0.035j) |

## Independent angular check

Let c be the cosine between incident propagation and receive direction. Let P and S be the dyads of the parallel and perpendicular unit vectors in their scattering plane. The ordinary formula sums separately in P and S. For the second calculation evaluate D = S + cP directly as the dot product of the two polarization vectors. Form M = P + cS by taking the dot product after crossing each vector with its propagation direction. With the usual Mie angular functions π and τ define u = τₙ − cπₙ = (n−1)cπₙ − (n+1)πₙ₋₁. The n-th term is proportional to

```text
πₙ (aₙ D + bₙ M) + u (aₙ P + bₙ S).
```

Here u vanishes for both dipoles. In particular a perpendicular electric receive channel can have D exactly zero. This avoids subtracting leading electric fields to obtain a small residual. Retain the phase of the translated center. At parallel or antiparallel directions take u = 0.

Compare 10 terms at 60 decimal digits to 14 at 90, and the two angular formulas at the higher setting. Then compare the original double radial series with that higher setting using Cartesian projections. Give maximum absolute complex differences divided by the corresponding peak. A flip crosses the 1e−12 relative null threshold between the old and the higher precision calculation. Count each look and channel.

| material | k₀a | orders and precision | angular | original | flips | max flipped reference / peak |
|---|---:|---:|---:|---:|---:|---:|
| solid | 2e-08 | 0 | 4.39e-16 | 4.826e-15 | 0 | – |
| magnetic | 2e-08 | 0 | 5.23e-16 | 6.726e-15 | 0 | – |
| weak | 2e-08 | 0 | 5.63e-16 | 9.407e-11 | 36 | 6.26762e-17 |
| matched | 2e-08 | 0 | 5.39e-16 | 8.344e-16 | 0 | – |
| strong | 2e-08 | 0 | 5.79e-16 | 4.633e-15 | 0 | – |
| shell | 2e-08 | 0 | 4.84e-16 | 1.613e-15 | 0 | – |
| double | 2e-08 | 0 | 4.79e-16 | 3.032e-15 | 0 | – |
| solid | 0.2 | 0 | 6.12e-16 | 4.149e-15 | 0 | – |
| solid | 2e-10 | 0 | 5.35e-16 | 9.221e-15 | 0 | – |
| weak | 0.02 | 0 | 7.73e-16 | 5.535e-11 | 0 | – |
| matched | 0.02 | 0 | 4.44e-16 | 3.708e-15 | 0 | – |
| shell | 0.2 | 0 | 4.51e-16 | 1.371e-15 | 0 | – |
| shell | 2e-10 | 0 | 5.9e-16 | 3.151e-15 | 0 | – |

The nearly transparent nonmagnetic case loses precision in the ordinary radial series. Report leakage at numerical zeros separately from dB errors. At the larger electrical size the weak returns remain above the numerical threshold. Both angular and radial checks are comparisons of expansions of the same spherical boundary problem. They cannot establish the accuracy of the arbitrary-shape solver.

## Repeat

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m pip install mpmath==1.3.0
nice -n 19 python -m checks.radial_precision >results/radial_precision.jsonl
python -m checks.radial_report
```

With the [saved coefficients](radial_precision.jsonl) only the last command is needed.
