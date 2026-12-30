# R3 transfer · GHOST with two-way feedback

**GHOST coupled to one lossless polarizable point outside a sphere matched the analytical coupled return within 0.011 dB across 576 looks at 3 GHz, while omitting feedback missed 0.5 dB on 81 looks.**

This is a two-way electromagnetic test. The incident plane wave and the bare sphere drive the point. The point drives new sphere current, which changes the field exciting that same point. GHOST solves for the sphere currents. Codex built the point coupling, the independent analytical reference and this study outside GRIM. The center of the point stays clear of the sphere. No contacting junction, triangular panel transfer or vehicle accuracy is demonstrated.

[Every look](levels.csv) · [Counts](summary.csv) · [Depth](depth.csv) · [Gain and loss](gains.csv) · [Cutoffs](convergence.csv) · [4 mm cuts](levels_4.png) · [10 mm cuts](levels_10.png)

## Conditions

A 20 mm radius perfectly conducting sphere is centered on the origin with its axis of revolution along +z. An ideal point at x = 24 mm responds only along x. A second case at x = 30 mm checks transfer to a 10 mm gap without changing the polarizability or method. The two separate loads share each modal factor. The test uses 48 and 96 straight meridian elements. Azimuth goes from +x toward +y over 0° through 355° in 5° steps. Elevations are 0° and 25° above the waterline. Each gap has 288 samples including VV and HH. At 0° elevation the incident V field cannot drive a radial response at the point, giving a bare-sphere check.

For exp(iωt) choose a fixed lossless electric point response with static polarizability volume α₀ = 2 × 10⁻⁶ m³. This defines an ideal single-frequency control without a finite object or a fitted material. Radiation damping is already included in the free-space point response. The regular scattered self-field from the sphere enters separately.

```
α = 1 / (1/α₀ + i k³/(6π))
χ = i k α / η
Re(1/χ) = η k²/(6π)
```

Here η is free-space impedance. For unit incident electric field let B be the complex bare-sphere return, U the radial field at the point including the incident wave, V the received far coefficient from a unit radial current moment including radiation via the sphere, and G the radial field scattered by the sphere back at that point per unit current moment. The exact solution of this scalar feedback equation gives the current moment I and total amplitude F.

```
I = χ (U + G I) = χ U / (1 − χ G)
F = B + V I
```

The no-feedback control uses I = χ U. It retains both transfer directions. It omits repeated interactions.

## Numerical and analytical calculations

[The driver](feedback.py) uses GHOST's signed equal-weight combined field systems and pole constraints. For each mode it solves the plane-wave and point-source columns together. It obtains U and G by testing the free-space electric Green function against the computed currents, with opposite angular order and no conjugation. V uses GHOST's separate far-field projection. The rotated incident and outgoing contributions carry exp(−imφ) and exp(+imφ) respectively. Reciprocity is a check on these independently computed directions. At the 4 mm gap and order 40, the relative difference between U and V divided by −ikη/(4π) is 2.79 × 10⁻⁷. The solver computes the current per unit point moment, so the changed sphere current is that column times I.

The analytical reference uses a smooth PEC sphere and the same point law. With the polar axis aligned to the point, take the scattered spherical Hankel coefficients dℓ of [the previous analytical calculation](../R3_ghost/README.md) for a unit current moment. At the point of radius b the radial component of curl H gives

```
G = η/(i k b) Σ ℓ(ℓ+1) dℓ hℓ⁽²⁾(k b)
```

The analytical outgoing field adds the incident dipole radiation to the sphere radiation. Reciprocity gives U from V. The bare return is the PEC Mie series. This reference uses no GHOST currents or modal matrices. Two checks in [checks.csv](checks.csv) address different errors. Raising spherical degree from 112 to 136 moved the return by at most 1.1 × 10⁻¹⁴ dB. Integrating the imposed source's far power over the full sphere with 48 Gauss points gave ∫|V|² dΩ/η = η k²/(6π) − Re G to 4.6 × 10⁻¹⁵ relative error. These check numerical convergence and the reaction sign. Neither is a physical uncertainty bound for a finite scatterer. No measurement is involved.

## What the extra modes buy

M is the highest retained absolute order. There are 2M + 1 signed modes. Order 7 was the [ordinary plane-wave stopping point](../R3_ghost/systems.csv) on this sphere, and 14 its cap. This experiment tests the consequence of applying those limits to the new problem. GHOST does not offer this point coupling in its ordinary plane-wave call.

| 96 elements | Gap | Relative error in G | Largest absolute RCS error | VV over 0.5 dB | HH over 0.5 dB | Over 3 dB |
|---|---|---:|---:|---:|---:|---:|
| Bare sphere | 4 mm | — | 2.772 dB | 17/144 | 80/144 | 0/288 |
| No feedback, M = 40 | 4 mm | — | 1.932 dB | 13/144 | 68/144 | 0/288 |
| Coupled, M = 7 | 4 mm | 20.64% | 0.819 dB | 0/144 | 20/144 | 0/288 |
| Coupled, M = 14 | 4 mm | 3.13% | 0.166 dB | 0/144 | 0/144 | 0/288 |
| Coupled, M = 40 | 4 mm | 0.146% | 0.0102 dB | 0/144 | 0/144 | 0/288 |
| Bare sphere | 10 mm | — | 0.628 dB | 0/144 | 16/144 | 0/288 |
| No feedback, M = 40 | 10 mm | — | 0.0335 dB | 0/144 | 0/144 | 0/288 |
| Coupled, M = 7 | 10 mm | 1.41% | 0.000984 dB | 0/144 | 0/144 | 0/288 |
| Coupled, M = 14 | 10 mm | 0.0785% | 0.000637 dB | 0/144 | 0/144 | 0/288 |
| Coupled, M = 40 | 10 mm | 0.0694% | 0.000635 dB | 0/144 | 0/144 | 0/288 |

At 4 mm the exact loop factor χG is 0.61764 − 0.08494i. GHOST gives 0.48903 − 0.08153i at M = 7 and 0.61673 − 0.08490i at M = 40. Substituting only the order-7 G into the analytical calculation produces 0.818 dB maximum error, compared with 0.819 dB when all four quantities come from GHOST. This isolates the main sensitivity to the self-field. At 10 mm the exact loop factor is only 0.03003 − 0.02395i.

At 4 mm, M = 10 was the first tested order with all levels inside 0.5 dB. The self-field required M = 19 to reach 1% relative complex error. At 10 mm these cutoffs were 2 and 8. The earlier [current convergence study](../R3_ghost/README.md) needed 32 and 13 respectively for the equatorial current. A cutoff depends on which observable is tested.

At M = 40 the maximum level error fell from 0.0430 to 0.0102 dB at 4 mm and from 0.00254 to 0.000635 dB at 10 mm when the meridian count doubled. Against the no-feedback control, 81 fine samples improved to within 0.5 dB and none were lost. Absolute error increased on 4 close and 18 distant samples. The gain inside 3 dB was zero. Every sample was in the first 10 dB below the peak of its exact cut, with maximum depth 4.320 dB. There are no deep-null data here.

At 4 mm, azimuth 135°, elevation 0°, HH, the exact level is −27.392 dBsm, 4.320 dB below peak. The 96-element no-feedback estimate gives −25.459 dBsm (+1.932 dB). Coupling gives −26.572 (+0.819) at M = 7, −27.225 (+0.166) at M = 14 and −27.381 (+0.010) at M = 40. All signed differences are test minus analytical, with levels computed as 10 log₁₀(4π|F|²).

![Azimuth cuts at the 4 mm gap](levels_4.png)

![Convergence against order for both gaps](convergence.png)

## Cost and repeat

| Fine modal run | Wall seconds | CPU seconds | Peak process MiB |
|---|---:|---:|---:|
| M = 7 | 10.51 | 4.42 | 136.3 |
| M = 14 | 12.44 | 5.74 | 150.8 |
| M = 40 | 18.70 | 13.80 | 285.2 |

Single observations on a shared Linux host with one worker. These include preparation, both point columns, plane waves, receiving tests and far-field projections. The final scalar combination and plotting are excluded. From M = 7 to M = 40, cost rose by 9.39 CPU seconds and peak RSS by about 149 MiB. M = 40 followed the coarser mesh in one process, so RSS includes that history. The [7](limited_7.csv) and [14](limited_14.csv) limits were run in fresh processes and agreed with truncation of the [long run](systems.csv) within 7 × 10⁻¹² dB. With the columns available the feedback correction requires only the scalar division above.

From the repository root at c7edff98 with the GRIM Linux environment, SciPy and Matplotlib, run

```bash
(cd PO_REVIEW_3/R3_transfer && python -B feedback.py && python -B feedback.py 7 && python -B feedback.py 14 && python -B score.py)
```

The script imports the sphere and dipole excitation from [the adjoining study](../R3_ghost/local.py). [Scoring](score.py) alone replays the saved modal outputs for [48](transfer_48.npz) and [96](transfer_96.npz) elements, plus orders [7](limited_7.npz) and [14](limited_14.npz). In each archive the leading dimension is indexed by signed order with Python indexing. The bare array then uses elevation and polarization, incoming and outgoing append gap, and the self-field uses gap only.
