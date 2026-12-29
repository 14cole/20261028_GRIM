# GHOST: the findings, repeated

The solvers are right but for one kind of part. The reviewer compared them with solutions of their own: spheres and coated or dielectric circles against exact series (spheres within 0.01 dB), energy and reciprocity of 116 random scenes, FMM against Dense and against a spectral solution, meshes against finer ones, sweeps in one and in two processes, and the saved files of the pages against runs in Python.

**1. An open thin dielectric strip stops the default sweep, or gives a wrong VV without a warning when the mesh is not checked. Confirmed.**
A strip of TYPE 1 with `thin_dielectric`, 150 mm wide, 0.5 mm thick, ε = 4.2 − 0.04j, on the Solver page:

- **Automatic**, 3.3 to 3.8 GHz: "Certified 2-D mesh convergence failed" after 2 of 6 frequencies, and no file.
- **Fixed, not checked**, 3.52 GHz: VV at 30° is −44.6 dB, the real slab has −67.4 dB. The error is 8 % of the peak. The page says "Quality checks passed, mesh not checked". HH is right.

The law for thin layers has a term that grows without limit for changes along the layer that are shorter than its thickness. At one such length the equations are singular, a resonance that the slab doesn't have. The short panels at the open ends reach it, so the error comes and goes with frequency and mesh.
A trial outside GHOST bounds that term as the slab does. On the same meshes, VV against the real slab:

| Strip | GHOST, worst / median | Bounded, worst / median |
|---|---|---|
| 150 mm, 0.5 mm thick, ε = 4.2, 3.3 to 3.8 GHz | 8.08 / 0.61 % of the peak | 0.22 / 0.22 % |
| 100 mm, 0.25 mm thick, ε = 2.8, 8 to 13 GHz | 2.22 / 0.23 % | 0.13 / 0.11 % |
| 60 mm, 0.5 mm thick, ε = 4.2, 2 to 6.5 GHz | 6.42 / 0.51 % | 0.58 / 0.47 % |

Until this is corrected, draw such a strip with its real thickness (TYPE 3).

**2. A round body of two dielectrics without metal is refused with a message about metal. Confirmed, small.**
"TYPE 2 conductors can only mix with dielectric interfaces …", though the drawing has no TYPE 2. Nothing wrong is computed.

Both went to the GHOST session.

Scripts: `ghost_strip_window.py CHECKOUT automatic|single START STOP STEP` (1), `ghost_strip_law.py`, `ghost_strip_panels.py`, `ghost_strip_auto.py` (1, trials), `ghost_two_dielectrics.py x split inner` (2). `ghost_kit.py` and `ghost_borkit.py` hold the reviewer's own series.
