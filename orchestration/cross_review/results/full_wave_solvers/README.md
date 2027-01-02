# Which full-wave solver should GRIM keep?

Review of **Full wave** (PO Solver tab, `main` at `d897b7639667083f5ad4a7f1f4549d05a6731700`; `full_wave.py` is the same on `fd2fc961`) and of Codex's solver (`tools/FULL_WAVE`, branch `codex/full-wave-solver` at `a1811dae`). This answers [the brief](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/cross_review/full_wave_solvers.md). Nothing was changed on `main` or on Codex's branch.

## Recommendation

**Keep Full wave. Don't exchange it for Codex's solver as that is now.**

- **Where Full wave fits in memory, it is right and takes the drawing as it is.** On a round body as long as your vehicles it misses 2 of 1,448 looks at 3 GHz in bare metal and 1 coated, against an exact solution.
- **Codex's solver goes further, but not within your goal at 10 GHz.** On the handoff's finer mesh it misses 63 of 1,448 looks in bare metal (4%) and 88 coated (6%), by up to 14 and 17 dB. About the finest mesh it accepts still misses 43 in bare metal, by up to 10.5 dB. At 6 GHz it is good on a finer mesh than the handoff used.
- **It doesn't go further by itself.** With nothing set and 26 GB free it refuses an 84 in finned vehicle at 6 GHz. The long reach needs about eight settings chosen by hand.
- **It refuses vehicles with a sharp nose and one exact mirror plane**, with a message that blames the drawing. Of the repository's three vehicles that have one such plane once they are drawn exactly symmetric, it refuses one.

**What you give up:** bare metal above about 5.6 GHz and coated skin above about 3.7 GHz, on 84 in vehicles with 26 GB free. Codex's solver is the only one of the two that gives an answer there. If you need that range more than each look within 3 dB, have Codex correct findings 1 to 4 below first, and compare again. Solving mirrored halves apart, as [`mirrored.py`](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/accuracy_goal/mirrored.py) already does outside GRIM, is the smaller step to take **Full wave** higher on symmetric vehicles.

## The two side by side

A look is **missed** if it is more than 3 dB off where the right level is -40 dBsm or more, or if it reaches -40 dBsm where it should lie below. Each grid has 1,448 looks: 181 azimuths, elevations 0, 10, 20 and 30, VV and HH. "Coated" is 1.4+65j ohm all over. My computer had 4 cores and 15 GB, without a graphics card.

| | **Full wave** | Codex's solver |
| --- | --- | --- |
| **1. Long round body, exact answer** | 3 GHz: 2 missed bare, 1 coated; largest difference 1.3 and 2.7 dB. Not run at 6 GHz and up | Handoff's finer mesh: 114 missed bare and 89 coated at 3 GHz, 36 and 49 at 6, 63 and 88 at 10. On a finer mesh 7 at 3 GHz, 14 at 6 and 43 at 10, bare |
| **2. Seven fins, finer meshes** | 3 GHz: 8 missed bare, 11 coated | Handoff's finer mesh: 46 bare, 24 coated. With fins and tips refined: 15 and 4. At 6 and 10 GHz the looks haven't settled on the handoff's meshes |
| **3. What a user gets with nothing set**, 26 GB free | Chooses its own mesh. Bare to 5.6–5.9 GHz, coated to 3.7–3.9 GHz on 84 in vehicles; above that it says so and names the highest frequency that fits | 3 GHz: plans 15 GB and 4 min bare, 12 GB and 7 min coated. 6 GHz: refused (needs 30 GB bare, 52 GB coated). 10 GHz: refused (too many triangles) |
| **4. The nine disputed looks** | Our references were too coarse on 4 | Right on 4, off on 5 |
| **5. Small round bodies, 0.5–3 GHz** | Bare: right, at most 4 missed per grid. Weak on reactive skin (5-150j ohm) on sharp edges: 160 and 534 missed | Bare: the same. Better on reactive skin: 0 and 232 missed on the same two |
| **6. False resonances** | Not repeated; [UPD-279](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-279/README.md) checked it | No sign of any: a ball through its first one stays within 0.12 dB of the exact answer, and three vehicles at the frequencies of UPD-279 move by at most 1.3 dB against 0.15 MHz beside |
| **7. Time and memory** | See [below](#time-and-memory). What it tells first is true | Faster on coated skin, needs less memory. Tells 2 to 4 times too much time on large runs |
| **8. Difficult meshes** | Right or refused in plain words. Refuses all solids that touch or cross | Joins touching and crossing solids, rightly. Refuses sharp noses with one mirror plane (finding 1) |
| **9. In a window, on Windows** | Cancels in 0.2–0.6 s, nothing left behind | No window of its own. From Python: cancels within 0.2 s at every stage, nothing left behind, also after it is killed |
| **10. Upkeep** | 1,800 lines, tests in GRIM | 23,800 lines; 8.8 MB without its records; 231 MB of records can't go to `main`. Foreign code only in the checks (Austin RCS Benchmark, permissive license) |

## Over azimuth

The vehicle with seven fins, where the two differ. Crosses mark missed looks. The reference is our finer solution with GRIM's equations, so it isn't fully independent of **Full wave**.

![Level and difference over azimuth, seven fins at 3 GHz](azimuth_vehicle_3GHz.png)

The round body has an exact reference that shares nothing with either solver, and shows the same:

![Level and difference over azimuth, round body at 3 GHz](azimuth_round_3GHz.png)

## Is Codex's solver right at 6 to 10 GHz?

The body is 2.13 m long and 152 mm thick, with an ogive nose cut flat at 4 mm radius, a boat tail and a flat base. It is drawn with 120 uneven sides, so that no solver can use the roundness. GHOST gives the exact answer; 12 and 20 elements per wavelength agree to 0.06 dB, and a radius as small as the drawing's flat sides are on average changes at most 0.15 dB. So the differences below are the solver's.

| Skin, GHz | Settings | Missed | By more than 3 dB | Largest, dB | Time | Memory |
| --- | --- | --- | --- | --- | --- | --- |
| Bare, 3 | **Full wave** | 2 | 0 | 1.3 | 73 s | 2.9 GB |
| Bare, 3 | Codex, coarser mesh of the handoff (A) | 51 | 45 | 14.5 | 84 s | 0.3 GB |
| Bare, 3 | Codex, finer mesh of the handoff (B) | 114 | 102 | 15.8 | 19 s | 0.5 GB |
| Bare, 3 | Codex, standard fineness | 7 | 4 | 4.2 | 66 s | 1.6 GB |
| Coated, 3 | **Full wave** | 1 | 0 | 2.7 | 346 s | 9.7 GB |
| Coated, 3 | Codex B | 89 | 81 | 21.0 | 53 s | 1.1 GB |
| Bare, 6 | Codex A | 74 | 48 | 9.2 | 122 s | 1.0 GB |
| Bare, 6 | Codex B | 36 | 14 | 4.4 | 128 s | 1.4 GB |
| Bare, 6 | Codex, standard fineness | 14 | 0 | 2.4 | 148 s | 1.9 GB |
| Coated, 6 | Codex B | 49 | 41 | 9.9 | 246 s | 2.8 GB |
| Bare, 10 | Codex B | 63 | 33 | 13.8 | 13 min | 4.4 GB |
| Bare, 10 | Codex, standard fineness, 0.19 wavelengths | 43 | 15 | 10.5 | 92 min, mostly with another run beside | 5.6 GB |
| Coated, 10 | Codex B | 88 | 74 | 16.9 | 27 min | 10.1 GB |

- **Comparing A with B can't show the error.** At 3 GHz the finer mesh misses more than twice as many looks as the coarser one. So the handoff's 22 and 40 looks that differ at 10 GHz are no measure of what is wrong.
- **Most misses at 10 GHz lie within 30 degrees of the nose**, and are the same with refined edges (60 instead of 63).
- **Flat triangles on the curved nose aren't the cause.** With the limit on the angle between mesh and drawing held (`geometry_tolerance=0.08`), 58 are still missed. A mesh 9% finer brings 43, so the mesh was too coarse, and 43 isn't the end of it. But 0.175 wavelengths is already refused (finding 2), so the solver can't show here where it would settle.
- **The solver says itself that something is off.** In both of these runs its warning is that the field inside the metal, which should vanish, reaches 1.2 and 1.6 times the incoming wave.
- **A body with a thin collar**, whose weak looks are few, is right with both: 1 missed at 3 GHz each, and 1 at 6 GHz with Codex B.

### The vehicle with seven fins

There is no exact answer here, so these compare with a finer mesh.

| Skin, GHz | Compared with | Handoff A | Handoff B | B with fins and tips refined | **Full wave** |
| --- | --- | --- | --- | --- | --- |
| Bare, 3 | finer, GRIM's equations | 66 | 46 | 15 | 8 |
| Coated, 3 | finer, GRIM's equations | 49 | 24 | 4 | 11 |
| Bare, 6 | finer, GRIM's equations | 37 | 31 | 6 | doesn't fit |
| Coated, 6 | Codex, fins and tips refined | 40 | 12 | – | doesn't fit |
| Bare, 10 | Codex, fins and tips refined | 36 | 10 | – | doesn't fit |

The 10 GHz run with refined fins and tips has 143,004 currents and took 24 minutes and 9.8 GB here. I have no finer one to check it with, because the mesher stops there (finding 2).

## Time and memory

The vehicle with four canards, 84 in, which has no exact mirror plane. 360 azimuths unless it says otherwise. "Told" is what each says before the run. "By hand" is the handoff's finer setting with edges, fins and tips refined, compressed on disk.

| | **Full wave**: told → took | Codex, nothing set: told → took | Codex, set by hand: told → took |
| --- | --- | --- | --- |
| Bare, 1 GHz | 23 → 20 s, 1.3 GB | 14 → 11 s, 0.9 GB | 14 → 21 s, 0.3 GB |
| Bare, 1.5 GHz | 26 → 28 s, 1.6 GB | 40 → 23 s, 2.2 GB | 40 → 49 s, 0.6 GB |
| Bare, 3 GHz | 62 → 75 s, 3.5 GB | 410 → 152 s, 4.9 GB | 414 → 160 s, 2.9 GB |
| Bare, 5 GHz | 636 → 691 s, 13.3 GB | not run | 2,955 → 1,048 s, 12.0 GB and 8.4 GB of disk |
| Coated, 1 GHz | 56 → 72 s, 3.9 GB | 21 → 13 s, 1.3 GB | 38 → 25 s, 0.5 GB |
| Coated, 1.5 GHz | 78 → 113 s, 5.0 GB | 66 → 32 s, 3.2 GB | 136 → 125 s, 1.3 GB |
| Coated, 3 GHz | 305 → 495 s, 13.8 GB | 875 → 404 s, 7.3 GB | 1,624 → 613 s, 6.0 GB |
| 14,400 looks at 1.5 GHz, bare | 239 → 158 s, 1.8 GB | **refused, wants 41 GB** | 180 → 211 s, 0.6 GB |
| 41 frequencies, 1–1.5 GHz, bare | 1,043 → 937 s, 1.8 GB | 981 → 924 s, 2.2 GB | 1,058 → 1,720 s, 0.6 GB |

The memory that **Full wave** tells is right within 0.2 GB. Its time on coated skin is told a third too short. With one exact mirror plane Codex's solver is faster: on the seven fins at 3 GHz, coated, 95 s and 1.2 GB against 597 s and 12.2 GB.

## Faults

**Codex's solver**

1. **A sharp nose in a mirror plane is refused**, at every frequency and number of sides I tried (ogive and cone, 72 and 180 sides, 1 to 6 GHz). At 3 GHz a tip with a radius of 5 mm is refused too, one of 15 mm is taken: "More than two faces share an edge. Declare a sheet junction or separate the solids" (`fullwave/topology.py:127`). The drawing is closed and sound; the half that the solver meshes itself folds at the tip. The straight-wing vehicle of the repository is refused once it is made exactly symmetric; as drawn, a little uneven, it is solved without the plane. The two with round noses are taken. Only `symmetry=false` helped; finer settings didn't. Scripts: [`tip.py`](tip.py), [`nose_radius.py`](nose_radius.py), [`symmetric.py`](symmetric.py). Sure.
2. **The mesher stops at 300,000 triangles**, fixed in `fullwave/solver.py:630`: "Meshing would exceed 300000 triangles. Check units and frequency". At 10 GHz this rules out standard fineness on both long bodies, and a drawing with 180 or 240 sides even on the coarse setting. Units and frequency were right. Sure.
3. **The automatic choice doesn't use what the solver can do.** It refuses at 6 GHz in 26 GB what runs in 3.6 GB with the right settings, and 14,400 looks at 1.5 GHz. Scripts: [`defaults.py`](defaults.py), [`timing.py`](timing.py). Sure.
4. **The handoff's large runs are too coarse**, and the handoff says too little of it. All twelve carry warnings of the solver itself, the coarser ones "Weak returns can be wrong by tens of dB". Script: [`long_round.py`](long_round.py). Sure.
5. `scratch_gb` isn't kept when the run fits in memory: it only warns. Minor.

**Full wave**

1. **Skins that absorb next to nothing (5-150j ohm) on sharp edges:** 160 of 1,448 looks missed on a disk at 2 GHz, 534 on a thin plate with a bare rim, where Codex's solver misses 0 and 232. Known, but larger than the page says. Your coating (1.4+65j) isn't affected like this: at most 30 on the thin plate, as with Codex's. Script: [`both.py`](both.py). Sure.
2. **The time for coated skin is told a third too short** (305 s told, 495 s taken at 3 GHz). Script: [`timing.py`](timing.py). Sure on this computer.

## The nine disputed looks

I solved each again with `mirrored.py` on finer meshes (47,000 to 81,000 unknowns). Script: [`disputed.py`](disputed.py).

| Vehicle, GHz | Nose / elevation, pol | Reference before | Codex | Finer reference | |
| --- | --- | --- | --- | --- | --- |
| Canards coated, 1.5 | 21 / 0, VV | -37.4 | -34.1 | -36.7 | Codex right |
| Canards coated, 1.5 | 156 / 0, VV | -40.4 | -35.4 | -35.5 | Codex right |
| Cruciform, 1.5 | 18 / 0, HH | -40.2 | -38.2 | -38.4 | Codex right |
| Cruise, 3 | 42 / 0, VV | -39.7 | -43.4 | -40.5 | Codex right |
| Canards, 3 | 164 / 10, HH | -42.2 | -39.1 | -40.1 | Codex off by 1 dB, across the floor |
| Canards, 3 | 51 / 20, HH | -43.1 | -39.3 | -43.8 | Codex off |
| Cruciform, 3 | 114 / 0, HH | -42.2 | -39.5 | -42.6 | Codex off |
| Cruciform, 3 | 115 / 0, HH | -38.6 | -34.8 | -37.9 | Codex off |
| Cruciform, 3 | 125 / 10, HH | -40.1 | -37.2 | -40.1 | Codex off |

Both references use GRIM's equations, so a fault that they share would not show. "Right" means not missed by the rule.

## What an exchange would take

- **Adapter:** Codex's `solve(mesh, [GHz], azimuths, elevations, …)` uses the same units and signs and returns F in meters for VV, HH, VH and HV. But it wants a grid of azimuths times elevations where the tab gives a list of looks; ohms per named block where the tab gives a normalized impedance; and its own `plan=True` in place of `Size`, `Plan` and `measured_speed`.
- **Progress:** it reports text, not seconds left. Cancelling works by a function that it asks, so the tab could keep its separate process.
- **The settings:** the adapter would have to choose them, as the automatic choice doesn't (finding 3).
- **The tab couldn't use yet:** open sheets, dielectrics, layers, and solids that touch. It has no entries for the first three.
- **The tab would lose:** vehicles with a sharp nose and one exact mirror plane, 14,400 looks unless set by hand, and a time that is told truly.
- **The branch can't be merged as it is,** because its history holds the 231 MB of records. The folder would have to be copied without them.

## What I didn't check

- **Nothing at 8 GHz was solved.** The exact answers are there, the runs aren't.
- **No independent answer for a finned vehicle above 3 GHz.** There is none; neither solver was held against SENTRi, CST or a measurement.
- **False resonances in Full wave.** I ran [`resonance.py`](resonance.py) on Codex's solver only.
- **The coated vehicle with seven fins at 10 GHz** wasn't solved on a third mesh. It is planned at 7 hours and 44 GB of disk.
- **Sheets, dielectrics and layers** in Codex's solver, and VH and HV.
- **A PC with 32 GB.** Codex's own choice was planned for 26 GB free; runs were on 15 GB, and on Windows on GitHub's computers, where the smaller cases ran.

## To repeat it

Each script says at its top how to call it. `long_round.py make` draws the bodies and `exact` solves them; `run_codex.py` and `run_full_wave.py` solve; `long_round.py score` compares. The workflow `full-wave-review-windows.yml` on this branch ran the Windows checks ([run](https://github.com/14cole/20261028_GRIM/actions/runs/53222331384)) and isn't meant for `main`.
