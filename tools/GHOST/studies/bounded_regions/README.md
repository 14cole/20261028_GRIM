# Radomes and other bodies with air, foam or layers inside

GHOST 2-D refused large radomes with metal inside because their condition number was above 1e6: at 10 GHz from about 0.7 m with a thin wall, and from 1 m with a thick one. The results were right: they agree with the exact series to a hundredth of a percent. The limit itself has to stay, because it stops wrong results elsewhere.

**The cause is the potential that GHOST uses in regions with an outer boundary, such as the wall, the air inside, foam or a layer.** Such a region is described by S + γD on its contours. On an outer contour S and γD nearly cancel, and the more so the larger the body is. That raises the condition number without making the result wrong. In lossy material the same potential also has false resonances at the holes.

**With the sign of γD reversed neither happens.** The proof is in `NUMERICAL_METHODS.md`, "The reversed potential of bounded regions". GHOST now solves a body a second time with this potential when only the condition limit refused it. The limit stays at 1e6, and a result that passes at once is not replaced.

## Radomes

Round radomes at 10 GHz with a metal cylinder of a quarter of the diameter inside, solved with the window's settings on four cores (`radomes.py`). The error is that of the complex field against the exact series.

| Diameter | Wall | Condition number, usual potential | Reversed potential | Result | Largest error |
|---|---|---|---|---|---|
| 0.18 m | 1.5 mm, eps 4.4-0.07j | 2.4e5 | 1.0e4 | at once, 8 s | 2.0e-4 |
| 0.36 m | the same | 3.3e5 | 2.6e4 | at once, 10 s | 1.7e-5 |
| 0.72 m | the same | 1.1e6 to 1.2e6 | 6.4e4 | **second solve, 68 s** | 7.8e-6 |
| 1.08 m | the same | 1.5e6 to 2.5e6 | 1.1e5 | **second solve, 207 s** | 3.0e-6 |
| 0.36 m | 8.4 mm, eps 3.2-0.03j | 1.6e5 | 5.2e4 | at once, 15 s | 5.5e-5 |
| 0.72 m | the same | 6.0e5 | | at once, 37 s | 1.3e-5 |
| 1.00 m | the same | 9.9e5 | | at once, 118 s | 8.8e-6 |
| 1.00 m, flat metal plate inside | the same | 1.5e6 to 1.7e6 | 1.1e5 | **second solve, 142 s** | 3.8e-6, against a finer mesh |

Bold: refused before. GHOST then tried three meshes, which took 141 s at 0.72 m, 352 s at 1.08 m and 235 s with the metal plate.

## Is it safe? 240 layered cylinders

`campaign.py` solves layered cylinders with the potential that GHOST chooses, and without a limit with either potential. The truth is the same polygon with cubic elements on a finer mesh, itself compared with the exact series.

| Bodies | Result at once | Largest error | Result of the second solve | Largest error | Refused |
|---|---|---|---|---|---|
| 80 beside a false resonance of the usual potential | 32 | 2.7e-3 | 48 | 8.8e-6 | 0 |
| 80 beside a real resonance of the body | 58 | 4.7e-3 | 8 | 7.1e-3 | 14 |
| 80 with one to three random layers | 79 | 3.2e-4 | 1 | 3.2e-6 | 0 |

- 41 of the 57 second solves used the reversed potential. The other 16 are lossy coatings on metal, for which GHOST already used the `core` potential. The largest error, 7.1e-3, is one of these.
- Beside a real resonance the field changes strongly with frequency, so the error of the mesh is larger, with either potential. All errors are below the 2 % that GHOST certifies.
- Very narrow real resonances stay refused with both potentials, as they should.
- With the reversed potential for all bodies, the errors would be 4 times smaller at the median, and at most 8.0e-6 beside false resonances.

## Drawings with a mistake

`mistakes.py` solves a box-shaped radome with 22 kinds of mistakes in the drawing, without a limit. The danger would be a wrong result that only the high condition number of the usual potential had stopped. There was none. GHOST refuses 18 of the drawings before it solves them. The other four, such as swapped materials, are solved as drawn. Their condition numbers are at most 1.5e5 with the usual potential, so the limit stopped none of them before either.

## Earlier checks, repeated

- The 57 coated cylinders with which the second solve of coated metal was tested (UPD-047) give the same as before: 23 results at once, 34 with the `core` potential, errors at most 8.5e-4.
- The board's review of coated bodies has eleven right drawings and fourteen with a mistake. The right ones are certified with errors of at most 4.1e-5. Of the others GHOST refuses twelve, as before. It solves a coated box in wrong units as drawn, and a gap of 1 micrometre without harm (error 9.1e-5).
- A skin whose inner contour consists of several arcs has a false resonance that no potential here removes. GHOST still refuses it there.

## Possible next step

The reversed potential could be used from the start. That would save the first solve and make the errors above smaller. But it would change every result of these bodies slightly, so it is the owner's decision.

## Repeat it

From `tools/GHOST`, with NumPy, SciPy and psutil:

    python studies/bounded_regions/radomes.py 6 12 24 36                          # about 5 minutes
    python studies/bounded_regions/radomes.py 33.4 --wall half --shape plate      # about 4 minutes
    python studies/bounded_regions/campaign.py ../.. --count 240 --results new.jsonl    # about 25 minutes
    python studies/bounded_regions/mistakes.py ../..                              # 2 minutes

`campaign.jsonl` has the values of each body. `series.py` is the exact series.
