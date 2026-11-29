# Complex reference for a coated circular conductor

The independent modal solver reproduces both complex polarizations for a concentric circular PEC core and homogeneous isotropic shell in free space. An independent ODE integration agreed to 5.1e−15 in each partial-wave coefficient and 3.2e−14 in the summed field across the tested controls. Four public GHOST solves with successively finer inscribed polygons converged to the exact translated circle at approximately second order. This validates polarization, amplitude, phase and units for the coated-circle tests.

## Calling the reference

```python
from coated_reference import bare_fields

fields = bare_fields(
    2.5e9,                     # Hz
    0.035, 0.050,               # core and outer radii, meters
    2.6 - 0.12j, 1.15 - 0.04j,  # relative permittivity and permeability
    [0.0, 30.0, 90.0],          # GHOST monostatic directions, degrees
    (0.011, -0.007),            # center, meters
)
te, tm = fields["TE"], fields["TM"]
```

TE corresponds to axial H and public VV, with zero normal derivative at the PEC core. TM corresponds to axial E and public HH, with zero field at the core. At the dielectric interface both fields are continuous. The interior derivative is scaled by 1/εr for TE and 1/μr for TM. GHOST's bare complex B gives scattering width |B|²/(4k). Centered backscatter equals −4i times the alternating sum of the scattering coefficients. Translation by c multiplies the field by exp(+2ik d·c) for source/observer direction d. No scale, phase or angle was fitted.

In each harmonic the reference solves a three-by-three system. The exterior field uses the incident regular Bessel wave plus the scattered outgoing Hankel wave of the second kind. The shell uses regular and irregular Bessel waves. The outer trace, outer scaled flux and core condition give three equations. Per-mode row/column scaling avoids a division by a core Bessel function at its zeros. The limiting-absorption sign for the index follows GHOST's exp(+iωt) convention. The companion ODE verifier shoots from the physical core condition to the exterior interface using radius and radial flux as state variables. It uses the product εrμr directly, without inner Bessel functions or a shell basis.

## Controls

- The ODE and direct Bessel systems were compared at 2.5 and 12 GHz, with a stronger-loss magnetic material, lossless shell and passive double-negative shell, and with the exact material/radii of the shared study. The existing GHOST analytic cylinder-width reference agreed to within 1.6e−14 relative. Nine extra modal orders did not change the reported sums at machine precision.
- With unit shell material, a finite annulus reproduced GHOST’s published complex bare-PEC field to within 5.8e−16. The zero-thickness branch agreed within 1.7e−16. For a lossy magnetic coating the independently solved positive-thickness fields tended to the bare-core limit. Reducing the shell thickness from 1e−4 through 1e−8 times the core radius reduced the discrepancy by approximately the same factor.
- Real shell parameters conservatively scatter each harmonic with |1+2aₙ|=1 to within 1e−12. Passive test parameters satisfied |1+2aₙ|≤1 within roundoff. The zero-order lossless harmonic reached unit scattering magnitude near 5.303599 GHz for TE and 1.501093 GHz for TM on the 31/43 mm specimen. The ODE and modal formulations both passed there. These are unit-strength partial-wave controls rather than estimates of resonance bandwidth. Separate fixtures put the inner argument at a zero of Y₀ for TM or Y₀′ for TE and remained finite.
- On the translated nominal specimen a finite-distance Hankel expansion was evaluated about the cylinder's own center, at observation locations 430 m and 860 m measured from the global origin. Extrapolating its 1/R term to infinity agreed with the implemented translation phase to 2.85e−9 TE and 1.05e−9 TM across all 180 directions. This check uses the actual displacement to each observation point.

## GHOST geometry and public field check

The target for this control was a circle of outer radius 50 mm with a concentric 35 mm PEC core centered at (+11, −7) mm. Material parameters were εr=2.6−0.12i and μr=1.15−0.04i at 2.5 GHz. Each input consisted of literal, inscribed polygons with the indicated number of sides on each boundary. Each edge had one P1 panel. Every solve supplied 180 angles to the public Dense solver, exported its .grim file and passed the existing GHOST quality gate. The field metric is the maximum absolute complex discrepancy across angles divided by the maximum exact amplitude for that polarization.

| Sides per interface | Total panels | TE field discrepancy | TM field discrepancy |
|---:|---:|---:|---:|
| 32 | 64 | 1.69539% | 0.41419% |
| 64 | 128 | 0.40310% | 0.11221% |
| 128 | 256 | 0.09792% | 0.02880% |
| 256 | 512 | 0.02411% | 0.00726% |

At 256 sides, the worst phase differences were 0.00935° TE and 0.00416° TM. Each refinement moved the physical polygon vertices onto the circle. Subdividing an unchanged 32-sided input converges to its polygon solution. Its difference from a mathematical circle includes the change in physical shape as well as discretization error. The analytic reference is specific to concentric, isotropic, homogeneous circular shells. Neither this control nor the limit tests establish accuracy of a different algorithm on eccentric, polygonal or narrow-gap coatings. Inputs with extreme special-function magnitudes may exceed the finite range of the double-precision modal implementation.

## Reproduction

All controls used unmodified GHOST sources at 0ebf02758a37f65237cc5fbadea7dda5f31b1892 and one CPU thread. Run from the directory containing this report. Supply new output directory names.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python validate.py /path/to/20261028_GRIM new-controls
python faceting.py /path/to/20261028_GRIM new-faceting
```

The results/ folder contains raw per-mode coefficients from both methods and complex angular fields in control_fields.npz, plus 26 control rows in controls.json. The shared benchmark’s ideal circular fields are stored under shared_circumscribing_circle_TE and shared_circumscribing_circle_TM. The four geometry files, production .grim exports and angular-error summaries are in faceting-results/. GHOST’s convention and GHOST's separate analytical width reference can be found in tools/GHOST/ghost_backend/validation/cylinder.py, with the combined regional TM Dirichlet selection in tools/GHOST/ghost_backend/twod/formulations/combined_regions.py.
