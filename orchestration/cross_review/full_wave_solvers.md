# Two full-wave solvers: which one should GRIM keep?

**Outcome, 2027-01-02:** the owner decided that GRIM keeps its own **Full Wave**, as the [report](results/full_wave_solvers/README.md) recommends and I do. Codex's solver stays out. Two updates follow, built by the PO Solver session: corrections for long bodies, then a compressed matrix ([causes, cures and measurements](../reviews/full_wave_long_bodies/README.md)). What stands below is the brief as the review got it.

For the new session that reviews Codex's solver. The owner wants to keep one in the end, and decides which. Your report is what they decide from.

| | Where | Version |
|---|---|---|
| **Full wave**, in the PO Solver tab | `GRIM_Backend/po/calculation/full_wave.py` on `main` | `7ddeb487` or newer |
| **Codex's solver**, runs without GRIM | `tools/FULL_WAVE/` on the branch `codex/full-wave-solver` | `a1811dae`, with [`HANDOFF.md`](https://github.com/14cole/20261028_GRIM/blob/a1811dae6320b2eb417298e8dfd7bee7c9331fcb/tools/FULL_WAVE/HANDOFF.md) |

Codex has finished. The figures in its handoff, and those on our pages, are claims to check. Read a script before you run it. The compiled libraries come from the source beside them: I built both again with Zig 0.13.0, and they are the same to the last byte. Change nothing in `main` or on Codex's branch. The general [rules for reviewers](README.md) hold.

## What the owner needs

- **Vehicles:** finned, 84 to 100 in long, bare metal and coated, all azimuths, from about 1 GHz up as far as it goes. The computer is a Windows PC with 32 GB and no graphics card, so about 26 GB are free.
- **Accuracy:** each look within 3 dB down to -40 dBsm. A weaker look only has to stay below -40 dBsm. Show level and difference over azimuth, not only shares ([the goal](../reviews/accuracy_goal/README.md)).
- **No preparation:** a closed CAD mesh as it is, with long thin triangles.

## What is known

From Codex's saved fields, recomputed in our [first look](../reviews/codex_full_wave/README.md). Don't repeat these tables. Solve one or two of the cases yourself to see that the saved fields come out of the solver.

- **Four vehicles at 1.5 and 3 GHz, 17,376 looks:** **Full wave** misses 56, Codex's normal meshes 24, its fine meshes 9. Where **Full wave** misses, Codex's fine solution and our reference agree on 50 of the 56.
- **Time and memory there** are about the same for both at 3 GHz. These drawings aren't exactly symmetric, so Codex's solver used no mirror plane on them.
- **Above 4.5 to 6 GHz** only Codex's solver goes on. A vehicle with one mirror plane took 24 minutes and 8.3 GB at 10 GHz in bare metal, 2 hours 27 minutes and 9.8 GB coated, and up to 26 GB of disk. Those runs were too coarse at the edges, see below.

## The main question: is it right at 6 to 10 GHz, and what does that cost?

**Changed on 2027-01-02.** After the handoff I solved the vehicle with one mirror plane with GRIM's equations on my own triangles ([result](../reviews/codex_full_wave/README.md#the-large-runs-against-a-separate-solution)). Codex's finer mesh misses 46 of 1,448 looks at 3 GHz in bare metal, 24 coated, and 31 at 6 GHz in bare metal. All but 3 of these are weaker than -20 dBsm. The cause is the mesh. The large runs used `quality="survey"` without `fin_refine`, and each carries the warning "Thin wall beside a coarse ungraded crease". My own solution with triangles as coarse misses the same looks. One finer row along the sharp edges takes its misses from 48 to 5, for 16% more unknowns. Comparing Codex's two meshes shows only 5 to 7 of its misses. At 10 GHz there is no separate solution yet. So start here:

1. **The large runs again, with finer edges:** `fin_refine` and `tip_refine` on, bare and coated, at 3, 6 and 10 GHz. Keep 0.208 wavelengths in between, and if it fits, try 0.154 with `grading` 0.5 as on the four vehicles. Say time, memory, disk and misses. My solutions lie in [`one_mirror/`](../reviews/codex_full_wave/one_mirror): `pec_3.npz`, `all_3.npz`, `pec_6.npz`. [`one_mirror.py`](../reviews/codex_full_wave/one_mirror.py) shows how to compare, and [`seven_fins.py`](../reviews/codex_full_wave/seven_fins.py) draws the vehicle. `fin_refine` looks for thin parts only, so check the rim of the flat base and thicker fins, too.
2. **Long round bodies at 6, 8 and 10 GHz**, bare and coated (1.4+65j ohm), against GHOST's exact solution: [`bodies.py`](../checks/full_wave/bodies.py), [`coated_round.py`](../reviews/UPD-275/coated_round.py). Move the corners a little, or cut a flat, so that the solver can't make use of the roundness. Its own check of the field inside the metal, which should be 0, reads 0.29 to 0.69 of the incoming wave at 10 GHz, against 0.02 to 0.13 on the four vehicles. Does that mean wrong levels?
3. **Which settings should a user get?** Say what the default chooses for a vehicle of this size at 3, 6 and 10 GHz, and its time, memory and disk. By its guide `fin_refine` comes on by itself only on bare metal with the default mesh, so a coated vehicle would go without it.

## Then

4. **The nine misses of the fine meshes**, all between -34 and -43 dBsm: is our reference off or Codex's solution? [`mirrored.py`](../reviews/accuracy_goal/mirrored.py) solves with GRIM's equations on finer meshes.
5. **Round bodies with an exact answer at 0.5 to 3 GHz**, for both: [`known.py`](../reviews/UPD-274/known.py), [`more_round.py`](../reviews/UPD-274/more_round.py), [`coated_round.py`](../reviews/UPD-275/coated_round.py). **Full wave** is weakest on thin sharp parts (a lens with a knife edge, up to 8.8 dB in single weak looks), on coatings that absorb next to nothing (5-150j ohm) and on thin plates with coated faces and a bare rim.
6. **False resonances:** the frequencies in [UPD-279](../reviews/UPD-279/README.md#on-false-resonances), each against a little beside it.
7. **Time and memory**, both on the same computer, one run at a time: 360 looks at 1, 1.5, 3 and 5 GHz, bare and coated all over; 14,400 looks at one frequency; 360 looks at 41 frequencies. What does each tell before the run, and is it true?
8. **Difficult meshes:** solids that touch or run into each other, open skins, very thin triangles, parts of very different size, inside-out faces ([`odd.py`](../reviews/UPD-274/odd.py)). Each must be right or refused in plain words.
9. **Behavior in a window:** cancel at each stage, too little memory or disk, closing during a run, two runs after each other, no scratch files left behind. On Windows too.
10. **Upkeep:** 23,800 lines against 1,800, its tests, and code from elsewhere with its license. It needs only NumPy and SciPy. The branch also holds 233 MB of records, which can't go into `main`.
11. **Published cases with measurements.** Codex's solver was compared with the metal aircraft, almonds and plates of UT Austin's benchmark ([PRIME](https://github.com/14cole/20261028_GRIM/blob/a1811dae6320b2eb417298e8dfd7bee7c9331fcb/tools/FULL_WAVE/results/PRIME.md), [AUSTIN](https://github.com/14cole/20261028_GRIM/blob/a1811dae6320b2eb417298e8dfd7bee7c9331fcb/tools/FULL_WAVE/results/AUSTIN.md)). Their calculation and measurements are the only answers here that neither Codex nor I made. Run **Full wave** on the bare metal ones by the same rule: the aircraft IVA and IVC at all four frequencies, almond IIIA and plate IIB. These models are about 9 in long, so 10.25 GHz there is like 1 GHz on a vehicle 8 ft long.

## What it would take to exchange them

The tab uses a few functions of `full_wave.py`: `skin_of` and `even` for the mesh, `Size`, `Plan` and `measured_speed` for the time and memory it tells first. A run uses `solved_fields(shape, looks, ghz, impedance=…)`, which returns F in meters for VV, HH and VH. Say what an adapter for Codex's solver would need, what of its abilities the tab could not use today (open sheets, dielectrics, layers), and what the tab would lose.

## Report

One table with a row for each point above and a column for each solver, the picture over azimuth for one vehicle where they differ, the faults found in either, and your recommendation in a few sentences. Say what you didn't check. Put the page on a branch of your own and post the link on [issue 81](https://github.com/14cole/20261028_GRIM/issues/81) with the form under "How to review", area "PO Solver".
