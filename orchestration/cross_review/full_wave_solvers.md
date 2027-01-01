# Two full-wave solvers: which one should GRIM keep?

For the new session that reviews Codex's solver. The owner wants to keep one in the end, and decides which. Your report is what they decide from, so measure both on the same bodies, on the same computer.

| | Where | Version |
|---|---|---|
| **Full wave**, in the PO Solver tab | `GRIM_Backend/po/calculation/full_wave.py` on `main` | `4b2e81a6` or newer |
| **Codex's solver**, runs without GRIM | `tools/FULL_WAVE/` on the branch `codex/full-wave-solver` | the commit that its `HANDOFF.md` names |

Start when `HANDOFF.md` is there. Its figures, and those on our pages, are claims to check. Read a script before you run it. Change nothing in `main` or on Codex's branch. The general [rules for reviewers](README.md) hold.

A [first look](../reviews/codex_full_wave/README.md) on 2027-01-01 held the fields of both on one rocket side by side. They agree there, and Codex's solver is faster and smaller. But that rocket has four equal fins, which it makes use of. So measure also **one vehicle with a fin removed**, where only one mirror plane is left.

## What the owner needs

- **Vehicles:** finned, 84 to 100 in long, bare metal and coated, all azimuths, from about 1 GHz up as far as it goes. The computer is a Windows PC with 32 GB and no graphics card, so about 26 GB are free.
- **Accuracy:** each look within 3 dB down to -40 dBsm. A weaker look only has to stay below -40 dBsm. Show level and difference over azimuth, not only shares ([the goal](../reviews/accuracy_goal/README.md)).
- **No preparation:** a closed CAD mesh as it is, with long thin triangles.

## What to measure, for both

1. **Four finned vehicles in bare metal**, 1.5 and 3 GHz, 724 looks, VV and HH. Drawings in meters, nose at +z and up at +x: [`drawings`](../reviews/accuracy_goal/drawings). Much finer solutions: [`references`](../reviews/accuracy_goal/references). [`by_level.py`](../reviews/accuracy_goal/by_level.py) gives the shares by level, [`edges_plot.py`](../reviews/accuracy_goal/edges_plot.py) the picture. **Full wave** now: 99.7% of 11,539 looks above -40 dBsm within 3 dB and 96.9% within 1 dB, 33 looks miss.

   These references use the same kind of equations as **Full wave**. So settle each look where the two solvers differ by more than 3 dB with a third solution, such as Codex's at its finest setting against [`mirrored.py`](../reviews/accuracy_goal/mirrored.py) with two cuts.
2. **The same with a thin coating** (1.4+65j ohm) on the body or all over, 1.5 GHz: [`references_coated`](../reviews/accuracy_goal/references_coated). **Full wave** now: 99.6 to 100%.
3. **Round bodies with an exact answer.** Bare: [`bodies.py`](../checks/full_wave/bodies.py) draws them and [`known.py`](../reviews/UPD-274/known.py) holds **Full wave** against them; more shapes in [`more_round.py`](../reviews/UPD-274/more_round.py). Coated all over or in part: [`coated_round.py`](../reviews/UPD-275/coated_round.py). GHOST gives the answers. **Full wave** is weakest on thin sharp parts (a lens with a knife edge, up to 8.8 dB in single weak looks), on coatings that absorb next to nothing (5-150j ohm) and on thin plates with coated faces and a bare rim.
4. **Above 5 GHz**, where **Full wave** runs out of memory. A finned vehicle has no reference there. Use long round bodies against GHOST at 8 and 10 GHz, and two settings of Codex's solver against each other on the finned ones.
5. **False resonances:** the frequencies in [UPD-279](../reviews/UPD-279/README.md#on-false-resonances), each against a little beside it.
6. **Time and memory**, one run at a time on an otherwise idle computer: 360 looks at 1, 1.5, 3 and 5 GHz, bare and coated all over; 14,400 looks at one frequency; 360 looks at 41 frequencies. Note what each tells before the run, and the highest frequency that fits into 26 GB.
7. **Difficult meshes:** solids that touch or run into each other, open skins, very thin triangles, parts of very different size, inside-out faces ([`odd.py`](../reviews/UPD-274/odd.py)). Each must be right or refused in plain words.
8. **Behavior in a window:** cancel at each stage, too little memory or disk, closing during a run, two runs after each other, nothing left behind. On Windows too.
9. **Upkeep:** lines of code, tests, compiled parts that can be built again from their source, packages beyond NumPy and SciPy, and code from elsewhere with its license.

## What it would take to exchange them

The tab uses a few functions of `full_wave.py`: `skin_of` and `even` for the mesh, `Size`, `Plan` and `measured_speed` for the time and memory it tells first. A run uses `solved_fields(shape, looks, ghz, impedance=…)`, which returns F in meters for VV, HH and VH. Say what an adapter for Codex's solver would need, what of its abilities the tab could not use today (open sheets, dielectrics, layers), and what the tab would lose.

## Report

One table with a row for each point above and a column for each solver, the picture over azimuth for one vehicle where they differ, the faults found in either, and your recommendation in a few sentences. Say what you didn't check. Put the page on a branch of your own and post the link on [issue 81](https://github.com/14cole/20261028_GRIM/issues/81) with the form under "How to review", area "PO Solver".
