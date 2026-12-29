# Item 13, coated cylinders and a weak contribution

Use the exact radial matching reference in reference.py. Compare genuine
arcs and inscribed chords with the same direct scalar transmission
boundary integral equations, quadrature orders and continuous physical
coating. Use 8, 16, 32, 64 and 128 panels per boundary with four unknown
samples per panel per trace. Repeat critical cases with higher order and
quadrature. Test both polarizations at every angle in cases.py.

The dip was chosen after searching for a small exact backscatter level.
A VV zero of the analytic solution is close to ka = 2.82243 and relative
permittivity 5.56016 - 0.05i. Keep a nonzero field near it. The externally
visible weak contribution of the 0.5 mm film is film minus air, including
complex phase. Use both total and difference fields.

Flag any local level error above 3 dB. Also report a stricter 1% peak
complex field gate. Require two Bessel truncations to agree within 1e-8
relative, and verify that an air annulus recovers the bare PEC cylinder to
1e-8. Inject a 2% scale fault to check the field gate and a factor of two
to check the level gate. Cost is expressed in panels, unknowns and matrix
entries, avoiding a speed claim on a shared host. No GHOST runs needed.

## Supplemental replays before the first GHOST run

After running the independent prototype, compare the most sensitive dip
and two control drawings in the production API. Use 16, 32, 64 and 128
sides for dip, repeat 16 in inches with N = 10, then 16 for magnetic, film
and air. Apply the same original gates against the ideal smooth model.
The high-order chord solver is a separate check of the drawn shape.
Its polygon corners converge more slowly. Treat unsteady polygon fields
as unresolved. Production refusals are separate from accuracy failures.
