# Local material-corner spectrum on the submitted airfoil

The repository's actual airfoil has four three-ray branch points and two distinct local sector configurations. Conductor and material meeting angles change the leading singularity substantially across polarizations. On the two all-dielectric junctions a complex-coefficient calculation crossed the shipping sharpness cutoff, but grading those actual junctions changed the 1 GHz far field by less than 1.2e−7 of peak. Retain shipping grading. Use material- and polarization-specific angular functions in a future local enrichment prototype if independent field tests warrant the extra work.

## Four physical branch points

The analysis read every line primitive and its type from `airfoil.geo` at main `394f7826bd80e69c71cd0d749424bcf45331c0be`. We assembled rays directly from the user-facing orientation, checked agreement of the two adjacent side labels for each angular sector, and separately queried the shipping material library at 1, 2, 5, 10, 15, and 18 GHz. The inline material constants stayed fixed at all six frequencies. Medium 1 has εr = 101.19−11.88i and μr = 3.45−3.47i. Medium 2 has εr = 7.41−0.40i and μr = 2.02−0.62i. Air has unit parameters. The comparison uses GHOST's exp(+iωt) convention, TE axial magnetic field and TM axial electric field.

| Coordinates (inches) | Physical sectors | Leading exponent ν, TE | Leading exponent ν, TM | Shipping magnitude-only surrogate, TE / TM, on the same literal rays |
|---|---|---:|---:|---:|
| (−11.75, ±0.0195) | PEC-bounded arc, 180° air + 88.556° medium 1 | 0.96269−0.00256i | 0.54547+0.03576i | 0.96261 / 0.55558 |
| (−0.4123, ±0.2501) | Periodic arc, 92.250° air + 177.795° medium 1 + 89.955° medium 2 | 0.90906−0.00172i | 0.89374+0.01961i | 0.90908 / 0.90321 |

For a local term u = r^ν Y(θ), field gradients scale as r^(ν−1). On the PEC-bounded arc a 1000-fold reduction in radius increases the magnitude of that particular leading gradient term by a factor of 23.10 for TM versus 1.29 for TE. The normalized radial phase of the TM term also changes by about −14.15°. The *coefficient* of a local term depends on the global illumination and can vanish. An angular exponent alone measures neither far-field error nor the value of adding mesh points. In this static limit the constants and angles determine the exponents; frequency controls how close to the corner the static approximation applies. File-defined frequency-dependent materials would require reevaluation.

## Independent checks

Separation of the static transmission equation gives −(βY′)′ = ν²βY in each angular sector, with continuous Y and βY′. Here β is 1/εr for TE and 1/μr for TM. The angular state is (Y, βY′/ν); each sector transfers this state with an explicit 2×2 trigonometric matrix. On a transmission-only junction require a periodic state. On PEC ends impose Neumann for TE or Dirichlet for TM. The first nonconstant mode was independently estimated with a finite-element angular generalized eigenproblem on meshes of approximately 100 and 200 elements per full circle, then refined against the analytic transfer characteristic. For every actual branch and both channels the 200-element finite-element estimate was within 3.69e−5 in the complex plane of the transfer root.

Eight analytic controls covered a homogeneous periodic full circle, a 270° homogeneous PEC wedge (ν = 2/3) and a pair of complex two-material PEC-bounded wedges, in both polarizations. For sectors π/2 and π one obtains a closed form: cos²(νπ/2) = β₁/[2(β₁+β₂)] for TE and β₂/[2(β₁+β₂)] for TM. Maximum discrepancy from the controls was 2.96e−10. The open-strip zero mode was excluded. Independent discretized argument-principle counts at two contour resolutions found no roots in 0.001 < Re ν < Re ν₁−0.01 and one around each quoted root. The height ±0.55 covers the relevant positive-real material band up to Re ν ≈ 1 by the angular energy identity. Zero and very near-zero roots below the numerical lower bound were outside the count. The principal symbol retained here omits finite-frequency lower-order terms.

## What changes in the actual mesh and field

The shipping non-hp sharpness routine already implements static sector transfer matrices. It uses positive-real 1/|ε| and 1/|μ| for its material weights, adjusts the apparent directions over the length of a mesh panel, takes the smaller of TE and TM, and adds special sharp grading for ν < 0.90. On the two air/material/material junctions the TM surrogate is 0.90321. The literal-ray full local problem gives Re ν = 0.89374. Running the production global P1 mesh builder at six frequencies confirmed that the surrogates kept the two dielectric junctions outside its separate sharp-vertex table. The two PEC-bounded junctions were already included. The shipping hp path calls a different protected-vertex rule and protects all four branch points. The passing 5 and 15 GHz Automatic release measurements used P3.

We changed only the two local three-medium exponents in memory and rebuilt the original specified meshes. At each test frequency one additional bisection appeared on each of the six incident sides. A fresh 1 GHz field solve for each variant used original N = −20, global P1 with grading, one numerical thread, Dense, both polarizations and 180 monostatic angles (0° through 358°). The native discrete quality gates passed on both. Results are un-certified specified meshes.

| Quantity | Shipping | Six additional panels |
|---|---:|---:|
| Panels | 1,962 | 1,968 |
| Largest system | 2,996 | 3,008 |
| Whole-process peak | 564.1 MiB | 563.9 MiB |
| Read through final .grim | 13.20 s | 11.84 s |

Every complex angular sample was compared. The maximum difference from shipping was 1.1844e−7 TE and 4.1310e−8 TM, normalized to the corresponding channel's shipping peak. One timing per case is insufficient to compare speed. An independent physical reference was not computed for this two-mesh comparison. These measurements support retaining current defaults; they do not establish that one mesh is more accurate or that other junctions will be equally insensitive. No matched far-field tests above 1 GHz were run for this local change. The remaining evidence at higher frequencies concerns mesh structure only.

## Reproduce

The raw exports are stock.grim and triple.grim; accompanying JSON contains gate, panel and system counts, time and memory. result.json has all rays with labels, angles, FEM estimates, full exponents, surrogate values and actual endpoint mesh lengths. checks.json holds the root counts and direct complex-field differences. These scripts require the dependencies of the specified checkout. Run from this directory on Linux, using its Python environment:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python junction.py /path/to/394f782 result.json
python impact.py /path/to/394f782 stock stock.out
python impact.py /path/to/394f782 triple triple.out
python verify.py
```

The trial overrides the mesh builder only inside the comparison process. This study did not implement a global Trefftz or multi-trace solver or change any production files.
