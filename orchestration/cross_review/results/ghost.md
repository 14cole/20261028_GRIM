# GHOST: the 6 findings, repeated

[Report](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8085961861) on `3a7772b8`. The numbers are those of the report. Scripts: [`ghost_findings.py`, `ghost_floor.py`, `ghost_big.py`, `ghost_before.py`, `ghost_cone.py`](../scripts).

**1. Round bodies of a very weak material. Confirmed, wider than reported, and older than the updates.**
A cone of air (εr = 1) should return nothing. With 14 panels per wavelength it returns −67 dBsm at 90°. A double cone without any flat face returns −76 dBsm with 10 panels and −82 dBsm with 14. `main` from before all updates gives the same numbers for these bodies. But it refused the cone of the report, for another reason, and UPD-074 lets that one through. Largest error of the field, as a share of the body's strongest field, against 60 panels per wavelength:

| Body | εr | 10 panels | 14 | 20 | 30 |
|---|---|---|---|---|---|
| *0.8 wavelengths wide, 0.2 high* | | | | | |
| cone with flat base | 1.05 | 24 % | 27 % | 9 % | 2 % |
| | 1.1 | 132 % | 8 % | 3 % | 2 % |
| | 1.3 | 5 % | 2 % | 1 % | 0 % |
| double cone | 1.05 | 43 % | 13 % | 8 % | 2 % |
| | 1.1 | 59 % | 7 % | 3 % | 1 % |
| | 1.3 | 5 % | 2 % | 1 % | 1 % |
| flat can | 1.05 | 17 % | 5 % | 15 % | 2 % |
| | 1.1 | 4 % | 3 % | 1 % | 1 % |
| *1.6 wavelengths wide, 2 high, against 40 panels* | | | | | |
| cone with flat base | 1.05 | 7 % | 2 % | 1 % | 1 % |
| | 1.1 | 2 % | 1 % | 0 % | 0 % |
| double cone | 1.05 | 21 % | 6 % | 1 % | 0 % |
| | 1.1 | 26 % | 2 % | 3 % | 0 % |

At εr = 2.5 the small cone and can are within 1 % with every mesh. The errors sit in the weak directions. The strongest level is right within 0.1 dB, except in three cases with 10 or 14 panels (up to 2 dB). Certified refused the reviewer's mesh. Survey says nothing.
So it takes a material close to air and either a small body or a coarse mesh. Expected: two sentences in `NUMERICAL_METHODS.md` beside the one about small contrast, with the number of panels per wavelength that such a material needs. A warning in the result only if it can be made to hit: one that goes by the material and the mesh alone would often be a false alarm for larger bodies.

**4. The wrong potential in the record. Confirmed.**
When Automatic solves a lossy coating again with the `core` potential, the result says `core_coating_used` and `reversed_potential_used` at once, and both channels say `reversed_potential_used` alone. The fields are those of `core`, bit for bit. The record is saved with the file. Expected: `core` alone, in the channels too.

**3. The FMM keeps a little more than its limit. Confirmed.**
With a limit of 48 MiB (50,331,648 bytes) it keeps 50,650,856 bytes, 0.6 % more. With 47 MiB it refuses. Expected: a last check after the root is factored.

**5. The commit in the list of Linux libraries. Confirmed.**
`69aade1f` has no `fmm_passes.c`, `fmm_nearfield.c` or `fmm_inverse.c`. `412b879a` has all sources. The list only documents the build. The checksums in it are right.

**6. The guide promises a second solve too broadly. Confirmed.**
`NUMERICAL_METHODS.md:1446` says that every body with closed bounded regions is solved again after a refusal, and points to "Second solve after a condition refusal". That section doesn't exist any more. Only a lossy coating on metal is solved again ("Second solve of a lossy metal coating").

**2. The exact cylinder for a hollow-like material. Confirmed, affects no result of GHOST.**
For εr = 0.001 and a radius of 40 wavelengths, the exact layered cylinder is 7 % off when the solid is written as two layers of the same material (split at 0.9 of the radius), 9 % at 80 wavelengths. The other 27 of my 30 cases are within 0.01 %. Only GHOST's own tests use this function, with ordinary materials. For the sphere the reviewer reports 0.1 %, which was not repeated. Expected: it refuses where it loses precision. Lowest priority.
