# Small parts on curved skins: an exact answer to compare Assembly with

Orchestrator session, 2026-12-31. A tool for reviews, not part of GRIM, and written without looking at any correction in GRIM.

A fastener's file from GHOST's run "Fastener in a flat skin" is right on a flat skin. On a curved one the field that reaches the part differs, most of all when the radar stands low above the part's own horizon.
For a part that is small against the wavelength, that field alone decides, and it is known exactly on a sphere and on an endless cylinder, also for looks at a slant to its axis.
By reciprocity the return holds it twice, once for the way in and once for the way out.

- [exact_small.py](exact_small.py): the exact fields and the return of a very small metal half sphere on a sphere (metal, or with a surface impedance), on a metal cylinder and on a flat skin.
  Checked: a sphere and a cylinder with a radius of 480 wavelengths agree with the flat skin within 0.3% of the strongest return for 99 looks around the part; at the horizon the fields are Fock's constants, 1.3990 and 0.7758; at a slant a cylinder answers like a sphere of the radius along the way.
- [small_part.py](small_part.py) `CHECKOUT sphere|cylinder RADIUS [GHZ=10] [SIDES=180]`: writes that part's file as GHOST does, lets Assembly put it on a mesh of the body (`Vehicle.add_3d_part`, `build`) and compares the file with the parts alone. About 5 s.

## `main` today (32429c8b), 10 GHz

How far Assembly's copy is off, in dB, by how far the radar stands above the part's horizon. First E in the plane of incidence, then E square to it. Median of the looks at every 5 degrees.

| Body | 0 to 5 degrees | 5 to 10 | 10 to 15 | 15 to 20 | 20 to 30 | 30 to 60 |
| --- | --- | --- | --- | --- | --- | --- |
| Cylinder, radius 38 mm, around it | +5.3 / −27.5 | +4.6 / −14.1 | +3.8 / −8.4 | +3.0 / −5.5 | +2.4 / −3.6 | +1.0 / −1.0 |
| The same at a slant, 30 to 60 degrees to its axis | +4.8 / −32.7 | +3.9 / −20.2 | +3.1 / −11.9 | +2.4 / −6.6 | +1.5 / −2.3 | +0.4 / −0.2 |
| Cylinder, radius 150 mm, around it | +5.1 / −20.3 | +3.7 / −8.5 | +2.6 / −4.2 | +1.8 / −2.3 | +1.1 / −1.3 | +0.2 / −0.3 |
| Cylinder, radius 600 mm, around it | +4.5 / −13.9 | +2.6 / −4.3 | +1.3 / −1.6 | +0.7 / −0.7 | +0.3 / −0.4 | 0.0 / −0.1 |
| Sphere, radius 38 mm | +3.8 / −23.9 | +3.2 / −13.1 | +2.8 / −8.0 | +2.3 / −5.2 | +1.7 / −3.1 | +0.7 / −0.8 |
| Sphere, radius 150 mm | +4.4 / −17.9 | +3.3 / −8.3 | +2.4 / −4.2 | +1.7 / −2.4 | +1.0 / −1.2 | +0.2 / −0.3 |

- Along a cylinder of 150 mm radius and more the copy is within 1 dB for E in the plane of incidence, and for E square to it from 10 degrees above the horizon on. At 38 mm it is 1 to 2 dB too weak in the plane of incidence below 15 degrees, at most 4 dB.
- E square to the plane of incidence also comes back with another phase, by 40 to 60 degrees near the horizon.
- At a slant within 5 degrees of the horizon, E square to the plane of incidence is up to 14 dB stronger on a cylinder than on a sphere of the same curvature along the way, because the creeping wave turns its plane. A correction that knows only the radius along the way can't see that. These returns are 15 dB and more below those of the other polarization.
- Below the horizon Assembly gives nothing. Exactly, 5 degrees below it the return for E in the plane of incidence is still about as strong as straight on: +1 dB at a radius of 38 mm, 0 at 150 mm, −2 at 600 mm.

## What it doesn't tell

A real fastener is not small at 10 GHz (0.375 in is a third of a wavelength), and parts near an edge, a fin or another part see other fields. For those take a full solution of the body with and without the part ([UPD-264/on_a_body.py](../UPD-264/on_a_body.py) for the nose of a round body).
