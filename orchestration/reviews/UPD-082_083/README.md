# UPD-082 and 083: two GHOST 2-D follow-ups that the owner approved

Commits `8e336c53` and `1fd50409` of the GHOST session, each on `main` 412b879a. The owner agreed to both on 2026-12-25, knowing that existing results change slightly.

**State: right.**

- **UPD-082.** Radomes and layered bodies are solved with the better formula (the "reversed potential") from the first solve. Until now GHOST solved them with the usual one, noticed that the result was not safe, and solved again.
- **UPD-083.** Symmetric bodies: when two mirror-image sides need refinement equally, both are refined. Until now the last digits of a sum decided, so Dense, Compressed and the fast multipole method could refine different sides.

## What changes for a user

- 23 of 2,330 recorded results change, all of layered bodies, by at most 0.04 percent of the peak. These are exactly the ones that the session had named.
- Bodies of metal, impedance or one material keep every bit, unless the tie of UPD-083 applies.
- Layered bodies are solved faster, because the second solve is no longer needed.

## What was checked

| Check | Result |
|---|---|
| Both commits read, with every caller | Sound |
| `at_once.py small`: 80 layered cylinders of 0.1 to 1 wavelength radius against the exact series | None refused, before or now. Largest error 1.7e-3 of the peak before, 1.3e-3 now |
| `at_once.py round`: 24 cylinders of 1 to 4 wavelengths, the same way | None refused. Largest error 7.5e-4 before and now. Solving took 170 s before, 104 s now |
| `at_once.py shapes`: 20 boxes, ogives, L-shapes, stars and wedges with walls, foam and metal inside, against cubic elements on a finer mesh | None lost. Error 8.1e-5 at the median before, 2.8e-5 now; at most 1.4e-3 before, 2.2e-4 now |
| `at_once.py resonant`: 32 rings right beside a narrow resonance | None lost. 15 refused, before and now the same. Error 1.2e-4 at the median before, 1.1e-4 now. Two results moved more, see below |
| `at_once.py mistakes`: 19 radomes drawn with a mistake | The same outcome as before for each: 13 refused, 6 solved |
| `symmetric.py`: 50 bodies with mirror lines and without, of metal, impedance, dielectric, coated, as radomes and sheets; Dense, Compressed and the fast multipole method | All three agree to 4e-9 of the peak or better. 48 bodies are the same bit for bit. Two get a mesh that is symmetric now, with 1 and 4 percent more unknowns and two thirds of the error. The field of symmetric bodies was uneven by up to 4e-5 of the peak, now by 1e-6 |
| `../UPD-071/in_the_app.py dome`: a radome of 1.1 m at 10 GHz with metal inside | Certified, with the fast multipole method in 52 s with 970 MiB (before: 61 s, 991 MiB), without it in 80 s with 3,082 MiB (before: 93 s, 3,063 MiB). Both ways agree to 7.5e-12 of the peak |
| All tests, together with the six Plotting updates | Linux 80 of 80 files, Windows 66 of 66, all 14 probes on both. The GHOST folder alone passes as well |

## Two rings right beside a resonance

Two of the 32 rings lie a tenth of a half width beside a resonance that is only 2e-4 and 5e-4 of the frequency wide. Their error went from 2.2 to 4.3 percent of the peak, and from 0.2 to 0.6 percent. `beside_resonance.py` solves them again with finer polygons in place of the circle:

| Ring | 120 sides | 240 sides | 480 sides |
|---|---|---|---|
| width 2e-4 | 2.2 % before, 4.3 % now | 1.1 %, 0.8 % | 0.1 %, 0.1 % |
| width 5e-4 | 0.2 % before, 0.6 % now | 0.6 %, 1.4 % | 0.1 %, 0.2 % |

Both versions go to the exact series. The error comes from the polygon, which shifts the resonance a little, and neither version is better there.
