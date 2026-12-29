# Item 13. Exact arcs near a VV minimum and on a thin coating

**Prototype circular arcs in the solver before seeking a file format change.**
The case for arcs is strongest near cancellations. For an ordinary magnetic
coating, 16 straight sides were already within 0.32 dB. The result for the
VV minimum below required 128 sides for 3 dB, while the prototype with 16
arcs gave 0.003 dB. Testing an opt-in in-memory arc on an existing circle
generator would establish whether the gain survives GHOST's own assembly.
An arc in the file alone cannot deliver this gain if integration still
uses straight panels. Preserve the arc in the positions, normals, measures,
close-pair quadrature and far-field evaluation. Mixed straight and curved
contacts and new input syntax would need separate work and approval.

## The sensitive case

The target is a metal cylinder of radius 37.5 mm coated to 50 mm with
relative permittivity 5.56 - 0.05i and relative permeability 1, at
2.6906569622 GHz. This nonzero case was selected near a zero of the
independent analytic solution. At 11.25 degrees GHOST certified the
16-sided model at VV |B| = 0.94264818, width -24.04578 dB relative to
1 m. The smooth cylinder gives 0.08380595, or -45.06728 dB. This is a
**21.02150 dB discrepancy**, 1025.88% of the VV peak in complex field.
The reference is constant over azimuth, so every angle is 0 dB below
the angular peak. VV is 35.18 dB below HH in the exact solution.

The cause is geometry, with high confidence. The 16-sided independent
calculation gives |B| = 0.94253473 at that angle. A GHOST repeat in
inches with N = 10 changed the discrepancy by 0.00003 dB. In
`tools/GHOST/ghost_backend/twod/geometry.py` lines 741–756 subdivision
preserves straight primitives. The solver gives the answer for the
drawing supplied.

Maximum absolute VV discrepancies against the smooth solution, in dB,
over the eight directions in `cases.py`, follow. The two prototype columns
use the same equations and four Gauss nodes per panel. Counts refer to
each surface. The final column checks the production answer against a
more accurate **polygon** computation using ten nodes per panel.

| Panels | GHOST chords | Prototype chords | Prototype arcs | GHOST vs polygon |
|---:|---:|---:|---:|---:|
| 16 | 21.02150 | 20.99768 | 0.002974 | 0.001045 |
| 32 | 11.89065 | 11.88227 | 0.000170 | 0.002583 |
| 64 | 4.94516 | 4.94149 | 0.000006 | 0.002230 |
| 128 | 1.54695 | 1.54617 | 0.0000002 | 0.000468 |

In the prototype the 16-arc system has 192 trace unknowns compared with
1,536 for 128 chords. An unstructured dense matrix would have 36,864 vs
2,359,296 complex entries. This rotational implementation stores only
one block row of 2,304 vs 18,432 entries per polarization and uses a
discrete Fourier transform to solve the block circulant system. These
are problem sizes. No timing or production speed gain is claimed.

## Controls and remaining uncertainty

* For the magnetic coating in `cases.py`, the GHOST 16-sided answers
  differ from the ideal cylinder by -0.02939 dB HH and -0.31148 dB VV.
  The independent polygon check differs from GHOST by at most 0.000063 dB.
  The prototype's 16 exact arcs agree with the smooth model to 0.000001 dB.
* The 0.5 mm film over a 49.5 mm metal core at 1.90853806 GHz has
  relative permittivity 4 - 0.1i. Subtracting complex fields with air
  replacing the film gives a contribution 95.64 dB below the bare core
  in HH and 36.46 dB below in VV. With 16 arcs the differences from the
  exact changes were at most 0.000024 dB HH and 0.000099 dB VV. GHOST
  with 16 sides was within 0.459 dB HH and 0.106 dB VV of the smooth
  changes. The independent 16-sided HH difference is sensitive to
  interpolation order and at ten nodes still differs from GHOST by
  0.925 dB. The source of this smaller residual is unresolved. The
  film is a continuous ring, so it provides no evidence for a seam.
* This is a normal-incidence, circular, concentric experiment. It
  does not test a general curved CAD profile, oblique incidence, thin
  material contacts ending at a corner, or round-body assembly.

## Checks and reproduction

The direct boundary integral equations use G = -i H0^(2)(kr)/4 with
exp(+i omega t). At the outer trace they enforce
(1/2 - K)u + S q = incident. On both coating boundaries they enforce
(1/2 + K)u - S q = 0 with the region's own normal derivative. The inner
conductor sets u = 0 in HH or q = 0 in VV. The coating flux on the outer
boundary is the exterior derivative times relative mu in HH or epsilon
in VV. Gauss cardinal interpolation is discontinuous between panels.
A split cubic quadrature treats the logarithm and the thin gap.

Separately, `reference.py` matches cylindrical Bessel functions and
their scaled derivatives using the metal radial condition. Truncating
at order 18 vs 28 changed the complex fields by at most 1.2e-16 relative,
including the film difference. Air coating agreed with a standalone PEC
series within 2.8e-16 relative. Raising angular-sector quadrature from
36 to 68 changed the 16-arc dip error by less than 0.000001 dB. Raising
interpolation from four to six nodes reduced it to 0.0000051 dB.
For the 16-chord dip the six, eight and ten node results differ from
the smooth cylinder by 21.01621, 21.01938 and 21.02045 dB. A 2% field
scale error tripped the 1% gate. Doubling the field tripped the 3 dB
gate at 6.021 dB.

Run from `bench/arcs` in the prepared single-thread environment with
the checkout and `grim/tools/GHOST` on PYTHONPATH. No solver modification
is needed.

```sh
python quick.py
python quick.py --live
python measure.py > output.log
python replay.py > ghost.jsonl
python validate.py > validation.log
```

The quick check recomputes the independent references and uses one
stored GHOST answer. The live option runs that certified case again.
The last three commands regenerate the full evidence, including
`levels.csv`, `fields.json` and the validated production amplitudes.
The original cases and limits were frozen in 1dac1e4 and the supplemental
replays in d8d4108 before any GHOST run for this item.
