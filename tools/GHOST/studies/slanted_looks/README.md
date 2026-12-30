# Slanted looks at gaps and coatings

A line response is solved in 2-D, looking straight across the line. This study measures what the line model does
when the radar looks along the line at a slant: which rule for the line coefficient agrees with an exact 3-D
solution of a line of finite length. The tilt is the angle out of the plane across the line. TM has the electric
field along the line (HH of a 2-D run), TE across it (VV of a 2-D run).

A straight line returns to a slanted radar only through its two ends. The coefficient of an infinitely long
line is exact on the cone of its scattered waves, which does not point back to the radar. The solutions here
therefore have ends.

## References

- `slot.py`: a filled slot of finite length in an infinite metal plane, solved in 3-D by matching at its opening.
  Checks: an air-filled slot obeys the exact `f*cos(tilt)` relation of bare metal on the cone to 1e-6; the matrix
  agrees with a direct integral; radiated and accepted power agree to 1e-10; both polarizations are reciprocal; more
  modes change the levels by about 0.05 dB in the runs of `gaps.py`; an independent slanted-groove solution of
  another session agrees within 0.05 dB.
- `strip.py`: a coating strip on an infinite metal plane as a lattice of electric and magnetic dipoles, finite
  against infinitely long.

`gaps.py` compares the rules. Lengths are 60 to 120 mm at 10 GHz, and the power is averaged over nine of them.

## Gaps up to 3 x 2 mm at 10 GHz (width 0.1, depth 0.07 wavelengths), with filling

Median and 90 % of the error in dB, over three widths, two depths, five fillings and five cuts:

| Tilt | TM, `B(f)` | TM, `B(f*cos)` | TE, `B(f)` | TE, `B(f*cos)` |
|---|---|---|---|---|
| 30 degrees | 0.4 / 1.5 | 3.0 / 4.0 | 2.3 / 2.6 | 0.7 / 2.2 |
| 45 degrees | 0.7 / 2.8 | 7.1 / 8.9 | 5.5 / 6.3 | 1.7 / 4.6 |
| 60 degrees | 1.2 / 4.0 | 13.8 / 16.0 | 11.1 / 13.4 | 3.2 / 7.3 |

In TM the frequency times the cosine is wrong even for bare metal: an air-filled gap is off by 17 dB at 60 degrees,
and by 5 dB without it. A small gap acts as electric and magnetic dipoles. Straight back to the radar their two parts
add as `1 + sin^2(tilt)`; on the cone they subtract to `cos^2(tilt)`. With the coupled slanted solution and closed
ends, TM is within 0.4 dB in 90 % of the cases and TE within 1.9 dB.

Differences of two GHOST runs of a 150 mm panel gave the same picture for three such gaps with `B(f)` in TM
and `B(f*cos)` in TE: within 3.2 dB in TM and 5.7 dB in TE up to 60 degrees.

`B(f*cos)` in TE holds up to a depth of about a sixth of a wavelength in the filling: typically within 1 dB up to 45
degrees and 2 dB at 60. An air-filled gap 6 mm wide and 2 or 5 mm deep is off by 4 to 8 dB at 60. Deeper gaps guide waves along their length in TE. There no line rule holds: errors of 10 to 29 dB occur
in all of them, at levels 20 to 40 dB below the broadside return.

## Coatings on flat metal, 4 x 1 mm at 10 GHz

Median error in dB over five cuts:

| Tilt | Filling | TM, `B(f)` | TM, `B(f*cos)` | TE, `B(f)` | TE, `B(f*cos)` |
|---|---|---|---|---|---|
| 30 degrees | resin | 17 | 22 | 0.4 | 2.7 |
| 60 degrees | resin | 28 | 52 | 1.4 | 13 |
| 30 degrees | lossy | 5.7 | 11 | 0.7 | 2.7 |
| 60 degrees | lossy | 17 | 41 | 2.2 | 13 |
| 30 degrees | absorber | 3.8 | 1.0 | 2.3 | 0.4 |
| 60 degrees | absorber | 3.6 | 9.6 | 11 | 2.1 |

The line model is too weak in TM, because a slanted wave also has a field across the layer, which the 2-D run in TM never has.
That return is 25 to 32 dB below the strongest one of the strip. The coupled slanted solution, received straight
back, is within 1.5 dB in all but one case, which lies in a null.

The dipole rule needs only the 2-D results at tilt 0. With `m = TM(90)`, `n = TE(90)` and `TE(phi) = n + e*cos^2(phi)`:

```text
TM(tilt, phi) = TM(phi) + e*sin^2(tilt)*sin^2(phi)
TE(tilt, phi) = TE(phi) + (m*cos^2(phi) - n)*sin^2(tilt)
```

It is within about 2 dB for these coatings, or 7 dB in a null. It fails for gaps in real panels, where the panel's edges
disturb `e` by more than the whole TM return of the gap.

## Not covered

Coated wedges and rounded edges: rods with a coating were tried, but a thin rod carries waves along itself to its ends,
and in TM no rule was near them. In TE `B(f)` was within 2.5 dB (median) up to 50 degrees. Corners of gap outlines and
closed rings were not solved here.
