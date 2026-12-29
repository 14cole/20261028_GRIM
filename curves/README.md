# Independent curved targets for item 8

`fields.json` stores complex monostatic fields as [real, imaginary] pairs.
These are computed fixtures for two synthetic contours. Neither target
comes from the Woo paper. There are no measurements or GHOST results here.

Use exp(+i omega t) and f = 299792458 k / (2 pi) Hz. Compare complex
amplitudes, including phase. In a Python test, with this directory on the
module path, call `fixtures.compare(case, angles, fields)` with case
`"ellipse"` or `"ogive"`, angles in degrees and a dictionary of complex
arrays keyed by `"HH"` and `"VV"`. The checker requires 1% maximum
complex error relative to each channel peak and 0.25 dB maximum local
level error. On a faceted approximation this comparison includes geometry
error. Refine the drawing separately.

From this directory, run `python fixtures.py` to check the stored fields
and five injected faults with NumPy alone. A sign change and 2% gain error
were both detected on each target. Exchanging the ellipse polarizations
also failed. To regenerate with SciPy, run
`OPENBLAS_NUM_THREADS=1 python generate.py`. `convergence.log` contains the refinement and fault checks.

## Dielectric circular-arc spindle

Rotate the positive-radius part of (rho + 0.075)^2 + z^2 = 0.125^2
about the z axis, in meters. The tips are at z = ±0.1 m. The external
wave number is 24 per meter. The homogeneous relative permittivity is
3 - 0.05i and relative permeability is 1. Incidence is along -z.
The axial fields are identical by symmetry, with
F = -0.00835506091 + 0.00189315398i m and RCS = 4 pi |F|^2.

The independent Maxwell ring sources from `../round/reference.py` fit the
four tangential components on the analytic arc. The arc parameter is
cosine-spaced to cluster samples near both tips. Increasing from 48 to
64 rings per side, moving the source surfaces and raising the angular
quadrature order changed F by 7.87e-6 relative. The weighted boundary
fit residual was 3.94e-5. A smooth-sphere check with the same radius,
frequency and material matched the Mie amplitude within 1.68e-7 relative.
The refinement study gives empirical evidence of convergence. No rigorous bound was derived.

## Perfectly conducting ellipse

The x and y semiaxes are 0.12 and 0.08 m. The wave number is 30 per meter.
The incoming phase is exp(+ik d dot x), with d pointing toward the radar
from +x toward +y at the recorded azimuth. HH sets the axial electric
field to zero. VV sets the normal derivative of the axial magnetic field
to zero. For each polarization the outgoing scalar far field is
(i/4) H0^(2)(kr) B. The stored B gives width |B|^2 / (4k).

The spectral method of fundamental solutions uses uniformly spaced
eccentric angles on an interior confocal ellipse. A sum of outgoing
Hankel waves satisfies the exterior Helmholtz equation. Least squares
fits the boundary data on three times as many points as sources.
A separate shifted grid tests the residual. Each source at y contributes
its fitted weight times exp(+ik d dot y) to the far-field Hankel coefficient.
For a circle the exact coefficient is the negative sum over integer m
of (-1)^m J_m(ka) / H_m^(2)(ka), replacing both functions by derivatives
for VV. Orders 20 and 30 agree within 1e-12 relative.

The largest complex change over 37 angles and both channels from 80 to
120 sources was 6.55e-15 of peak. The final independent-grid residual was
below 6e-15 and the exact-circle check differed by less than 8e-15 of
peak, consistent with double-precision roundoff.
