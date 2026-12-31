# Small parts on curved skins: an exact answer to compare Assembly with

Orchestrator session, 2026-12-31. A tool for reviews, not part of GRIM, and written without looking at any correction in GRIM.

A fastener's file from GHOST's run "Fastener in a flat skin" is right on a flat skin. On a curved one the field that reaches the part differs, most of all when the radar stands low above the part's own horizon.
For a part that is small against the wavelength, that field alone decides. On a sphere and on an endless cylinder it is known exactly, also for looks at a slant to its axis, and on any round body with a nose, an edge or a rear end it comes from the currents of GHOST's round-body solver.
By reciprocity the return holds it twice, once for the way in and once for the way out.

- [exact_small.py](exact_small.py): the exact fields and the return of a very small metal half sphere on a sphere, on an endless cylinder and on a flat skin, all of metal or with a surface impedance.
  Checked: a sphere and a cylinder with a radius of 480 wavelengths agree with the flat skin within 0.3% of the strongest return for 99 looks around the part; at the horizon the fields are Fock's constants, 1.3990 and 0.7758; at a slant a cylinder answers like a sphere of the radius along the way.
- [exact_round.py](exact_round.py): the same anywhere on a round body, metal or with a surface impedance. Checked against the Mie series on a sphere of 2 wavelengths radius: metal within 0.0044 of 1.32, impedances of 0.1+0.2j, 0.5 and 0.3−0.3j within 0.0038 of 1.31, 0.0015 of 0.25 and 0.0018 of 0.26.
- [full_wave_check.py](full_wave_check.py) `CHECKOUT RWG_FOLDER`: holds exact_round.py against a full-wave solution that shares nothing with it, a whole cone and tube with a real half sphere less the same mesh without it. One wavelength behind a cone of 15 degrees and one wavelength radius, looks within 20 dB of the strongest:
  a half sphere of 0.05 wavelengths agrees within 1 dB (median 0.4), and within 30 degrees of the nose all looks differ by the same 0.4 dB. One of 0.1 wavelengths differs there by an even 0.7 dB, and by an even 1.1 dB half way up the cone. The difference shrinks with the size of the half sphere, and it doesn't change with the look.
- [small_part.py](small_part.py) `CHECKOUT sphere|cylinder RADIUS [GHZ=10] [SIDES=180] [ZETA=0] [ROLL=0]`: writes that part's file as GHOST does, lets Assembly put it on a mesh of the body (`Vehicle.add_3d_part`, `build`) and compares the file with the parts alone. About 5 s.
- [near_ends.py](near_ends.py) `CHECKOUT tube:RADIUS|end:RADIUS|cone:RADIUS:DEG|ogive:RADIUS:LENGTH|round:RADIUS [GHZ=10] [ZETA=0] [ROLL=0] [nose]`: the same on bodies with ends. 10 to 100 s, less once the exact answers are kept (`EXACT=FOLDER`).
  `ROLL` turns the part, which is round, about its own axis: nothing may change.
- [any_shape.py](any_shape.py) `CHECKOUT[,CHECKOUT...] RWG_FOLDER SHAPE[,SHAPE...]`: the same on bodies that aren't round, also with fins, a pod or a channel beside the part, about 3 wavelengths in size, against my own full-wave solution. The body's currents give the field at the part's place.
  Checked: on a short tube it agrees with exact_round.py within 0.6 dB for all looks within 20 dB of the strongest, with triangles of 0.1 and of 0.075 wavelengths. 3 to 23 s for each body.
- [build_time.py](build_time.py) `CHECKOUT`: how long Assembly takes for 200 copies.

Used for [UPD-273](../UPD-273/README.md), with the trial [twist_and_slim_noses.diff](twist_and_slim_noses.diff). [twist.diff](twist.diff) is an early form of its second part alone.

## Without a correction (`main` 32429c8b), 10 GHz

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

A real fastener is not small at 10 GHz (0.375 in is a third of a wavelength), and parts beside a fin or another part see other fields. For those take a full solution of the body with and without the part ([UPD-264/on_a_body.py](../UPD-264/on_a_body.py) for the nose of a round body).
