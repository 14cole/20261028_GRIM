# Radomes and other bodies with air, foam or layers inside

GHOST 2-D describes the field in each region by a potential on its contours. Until December 2026 it used S + γD everywhere. In regions with an outer boundary, such as the wall, the air inside, foam or a layer, it now uses S - γD, the *reversed* potential. The field it computes is the same, but the condition number is lower and the error on the same mesh is mostly smaller.

**Why S + γD was a poor choice there.** On an outer contour S and γD nearly cancel, and the more so the larger the body is. That raises the condition number without making the result wrong. Large radomes with metal inside were refused for it: at 10 GHz from about 0.7 m with a thin wall, and from 1 m with a thick one. In lossy material the same potential also has false resonances at the holes, where results can be wrong.

**With the sign reversed neither happens.** The proof is in `NUMERICAL_METHODS.md`, "The reversed potential of bounded regions". The limit of 1e6 for the condition number is unchanged, because it stops wrong results elsewhere.

Not affected: metal, a single dielectric, sheets, layers with an open end, media with gain. A lossy coating on metal also keeps S + γD, with a second solve with the `core` potential for bodies that the limit refuses (see "Lossy coatings on metal").

## Bodies of many shapes

`shapes.py` solves 27 kinds of bodies at sizes of 0.02, 1 and 3 wavelengths with both potentials, as the window does, but without a limit. The truth is a finer mesh with cubic elements. It is computed with both potentials, and they agree to 3e-7 or better: **both converge to the same field**.

The change affects 11 of the kinds: radomes over metal, impedance bodies and glass, foam cores, glass in glass, two dielectrics side by side, glass beside metal, and metal with a lossless coating, with three layers or with an impedance surface.

| Size | Bodies | Error, S - γD over S + γD: median (range) | Largest error, S + γD | S - γD | Largest condition number, S + γD | S - γD |
|---|---|---|---|---|---|---|
| 0.02 wavelengths | 8 | 1.00 (0.98 to 1.12) | 4.3e-2 | 4.2e-2 | 5.2e3 | 5.2e3 |
| 1 wavelength | 11 | 0.72 (0.51 to 1.89) | 1.7e-4 | 1.4e-4 | 5.6e4 | 3.6e3 |
| 3 wavelengths | 11 | 0.21 (0.05 to 1.02) | 2.0e-4 | 6.6e-5 | 3.6e5 | 1.7e4 |

The larger the body, the more it helps. The errors of a few percent at 0.02 wavelengths have nothing to do with the potential. GHOST's automatic mode uses few panels on such small bodies, and it refuses some of them because quadratic and cubic elements differ by more than 2 %.

## Radomes

Round radomes at 10 GHz with a metal cylinder of a quarter of the diameter inside, solved with the window's settings on four cores (`radomes.py`). The error is that of the complex field against the exact series.

| Diameter | Wall | Condition number, S + γD | S - γD | Time | Largest error |
|---|---|---|---|---|---|
| 0.18 m | 1.5 mm, eps 4.4-0.07j | 2.4e5 | 1.0e4 | 5 s | 2.0e-4 |
| 0.36 m | the same | 3.3e5 | 2.6e4 | 10 s | 1.2e-5 |
| 0.72 m | the same | 1.1e6 to 1.2e6 | 6.4e4 | **46 s** | 7.8e-6 |
| 1.08 m | the same | 1.5e6 to 2.5e6 | 1.1e5 | **156 s** | 3.0e-6 |
| 0.36 m | 8.4 mm, eps 3.2-0.03j | 1.6e5 | 5.2e4 | 12 s | 5.5e-5 |
| 0.72 m | the same | 6.0e5 | 7.4e4 | 45 s | 1.3e-5 |
| 1.00 m | the same | 9.9e5 | 1.0e5 | 136 s | 8.8e-6 |
| 1.00 m, flat metal plate inside | the same | 1.5e6 to 1.7e6 | 1.1e5 | **118 s** | 3.8e-6, against a finer mesh |

Bold: refused with S + γD, after three meshes that took 141 s at 0.72 m, 352 s at 1.08 m and 235 s with the metal plate. For a while GHOST solved these a second time with S - γD after the first refused mesh. That took 68 s, 207 s and 142 s. One solve takes equally long with either potential.

## Is it safe? 240 layered cylinders

`campaign.py` solves layered cylinders with the potential that GHOST chooses, and without a limit with either potential. The truth is the same polygon with cubic elements on a finer mesh, itself compared with the exact series.

| Bodies | S - γD | Largest error | Lossy coating on metal, S + γD | Largest error | `core` | Largest error | Refused |
|---|---|---|---|---|---|---|---|
| 80 beside a false resonance of S + γD | 61 | 8.0e-6 | 5 | 2.8e-5 | 14 | 8.8e-6 | 0 |
| 80 beside a real resonance of the body | 46 | 4.8e-3 | 18 | 4.7e-3 | 2 | 7.1e-3 | 14 |
| 80 with one to three random layers | 73 | 6.5e-5 | 7 | 4.1e-5 | 0 | | 0 |

- On the 179 bodies with S - γD that also have a result with S + γD (without a limit), the error is 0.22 times that of S + γD at the median. It is larger in 21, at most 9.7 times (6.1e-5 to 5.9e-4). That body lies beside a real resonance.
- 41 of the bodies with S - γD were above the limit with S + γD, 34 of them beside a false resonance.
- The same 14 bodies are refused as before, all beside very narrow real resonances: 12 for the condition number, two because the meshes differ too much. That is as it should be.
- Beside a real resonance the field changes strongly with frequency, so the error of the mesh is larger, with either potential. All errors are below the 2 % that GHOST certifies.

## Drawings with a mistake

`mistakes.py` solves a box-shaped radome with 22 kinds of mistakes in the drawing, without a limit. The danger would be a wrong result that only the high condition number of S + γD had stopped. There was none. GHOST refuses 18 of the drawings before it solves them. The other four, such as swapped materials, are solved as drawn. Their condition numbers are at most 1.5e5 with S + γD, so the limit stopped none of them before either.

## Lossy coatings on metal

One closed lossy coating on metal keeps S + γD, and gets a second solve with the `core` potential when the limit refuses it. S - γD is not clearly better there. In the 36 such bodies of the campaign with a result from both, its error is 0.65 times that of S + γD at the median, but larger in 10. Beside real resonances it was refused in two of the 16 bodies that the `core` potential solves: once for the condition number, whose estimate is only balanced for `core`, and once because the meshes differed too much. `shapes.py` also prints the three coatings of its set with all three potentials.

## Earlier checks, repeated

- Coated metal gives the same as before, bit for bit: the 46 such bodies of the campaign, and the 57 cylinders with which the `core` potential was tested (UPD-047), where the errors are at most 8.5e-4.
- The board's review of coated bodies has eleven right drawings and fourteen with a mistake. All have the same outcome as before. One is affected, a ferrite box 1 micrometre beside metal: its condition number falls from 8.0e4 to 2.3e3, and its largest error stays at 9e-5.
- The 120 bodies of `studies/corner_grading/layers.py` get the same elements and the same condition numbers.
- A skin whose inner contour consists of several arcs has a false resonance that no potential here removes. GHOST still refuses it there.

## Repeat it

From `tools/GHOST`, with NumPy, SciPy and psutil:

    python studies/bounded_regions/shapes.py                                      # about 6 minutes
    python studies/bounded_regions/radomes.py 6 12 24 36                          # about 4 minutes
    python studies/bounded_regions/radomes.py 33.4 --wall half --shape plate      # about 3 minutes
    python studies/bounded_regions/campaign.py ../.. --count 240 --results new.jsonl    # about 25 minutes
    python studies/bounded_regions/mistakes.py ../..                              # 2 minutes

`shapes.jsonl` and `campaign.jsonl` have the values of each body. `series.py` is the exact series. Set `GHOST_2D_COATING_POTENTIAL=standard` to solve with S + γD everywhere.
