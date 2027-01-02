# Full Wave: one way to measure time, memory and accuracy

For the study in [`full_wave_efficiency.md`](../../cross_review/full_wave_efficiency.md). Both investigators and the orchestrator use this script, so that their numbers can be put side by side.

```
python measure.py CHECKOUT list                                # the cases
python measure.py CHECKOUT rocket_3 save=before.npz            # one run, and keep its field
python measure.py OTHER_CHECKOUT rocket_3 against=before.npz   # another version, and how far its field is from the first
python measure.py CHECKOUT rocket_3 cores=4                    # as on a computer with four cores
```

It needs what GRIM needs, and `psutil` and the folders beside it on this branch. It starts the solver as the Full Wave tab does, with the triangles, threads and processes that the version chooses.

## The cases

| Case | Body | The right field |
|---|---|---|
| `rocket_1`, `rocket_3`, `rocket_6`, `rocket_10` | Finned rocket, 96 in, bare | 3, 6 and 10 GHz: GRIM's equations on finer triangles |
| `canards_3` | Round body with four canards and four tail fins, 84 in, bare | the same |
| `canards_3_magnetic`, `canards_6_magnetic` | The same, coated all over with GRIM's example of a magnetic material | 6 GHz: the same |
| `round_3`, `round_6`, `round_10` | Long round body, 84 in, bare | GHOST's solver for round bodies, which is exact for this outline |
| `round_5_dielectric`, `round_6_magnetic` | The same, coated all over | the same |
| `canards_sweep` | 41 frequencies from 1 to 3 GHz, 361 looks | none, compare with `main` |
| `canards_many_looks` | 3 GHz, 14,400 looks | none, compare with `main` |

The others have 724 looks in VV and HH: elevations 0, 10, 20 and 30, and 181 azimuths from the nose to the tail. A look is missed if it is more than 3 dB off where the right level is -40 dBsm or more, or if it reaches -40 dBsm where it should lie below.

Single precision, moved triangles and the packed matrix leave some scatter of their own. Solve a case twice with `main` before you call a difference a gain or a loss.

## Other bodies, to try to break an idea

- All four drawn vehicles: [drawings](../accuracy_goal/drawings), with finer solutions at 1.5 and 3 GHz [bare](../accuracy_goal/references) and at 1.5 GHz [coated](../accuracy_goal/references_coated). [`apart.py`](../accuracy_goal/apart.py) compares.
- Frequencies at which a field is trapped inside the closed body: [`false_resonances.py`](../full_wave_long_bodies/false_resonances.py).
- Partly coated tubes and a thin disk, against GHOST: [`partly_coated.py`](../full_wave_long_bodies/partly_coated.py).
- Small round bodies, cans, disks and cones with coatings, against exact series and GHOST: [`coated_round.py`](../UPD-275/coated_round.py).
- Open, touching, crossing and turned meshes: [`odd.py`](../UPD-274/odd.py).
- A wave that runs along the skin: [`wave_along.py`](../full_wave_long_bodies/wave_along.py).

## Before the study

The numbers of `main` follow here once both updates are in. They are the ones to beat.
