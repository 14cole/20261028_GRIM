# Where can PO be trusted at 6 to 10 GHz?

## Outcome, 2027-01-02

[Codex's report](https://github.com/14cole/20261028_GRIM/blob/codex/po-at-6-to-10-ghz/PO_6_TO_10/REPORT.md) is in, and the orchestrator's own count gives the same. [The page with the rule, all counts, the solutions and three pictures](../reviews/po_6_to_10_ghz/README.md).

- **Where PO can be believed hangs on the level that it shows, not on the direction.** On bare metal at 6 GHz at least 90% of its values are within 3 dB from these levels on: single looks from 0 dBsm, averages over 5 or 10 degrees of azimuth from -5 dBsm, over 30 degrees from -10 dBsm. At 10 GHz the levels are +5, 0, -5 and -15 dBsm, and at 6 GHz with a magnetic coating all over -15, -30, -35 and -40 dBsm, each for single looks and averages over 5, 10 and 30 degrees.
- **Near the nose** bare vehicles hardly ever reach these levels. PO is often too low there.
- PO with GHOST's round body has nearly the same limits. It helps right at the nose.
- Vehicles with large wings are the hardest. Without them the levels at 10 GHz would have been 10 to 15 dB lower.
- **The seven updates:** one fault, and it is older than they are. Two solids whose outer skin changes eight times or more from one to the other are refused with GHOST's round body. Repeated and passed on to the PO Solver session.

What GRIM's guide says about it is the owner's decision.

The brief, as it was given:

For a Codex session that knows the PO Solver, best the one that did its nineteen reviews and the trial of the coupled solver. From the orchestrator session, 2027-01-02.

PO stays in GRIM as the quick method, whatever full-wave solver is kept beside it. At 10 GHz it is the only one that answers in seconds on a desktop PC. Its user wants answers within 3 dB, for whole vehicles down to -40 dBsm, and has to know which of them to believe.

**This is no general review.** It has two parts and one report.

## Where to work

Repository `14cole/20261028_GRIM`, a new branch `codex/po-at-6-to-10-ghz` from `main`, in a new folder `PO_6_TO_10/`. Nothing in GRIM changes. No pull request, and no change to `main` or other branches. The [general rules for reviewers](README.md) hold.

## Part 1: seven updates that nobody but me has checked

They went into `main` after your last look at GRIM's own PO, and each changes its results or what it takes. Try to break them. An exact solution decides, not GRIM's own tests.

| Merge commit | What it changed | Where |
|---|---|---|
| `31d744ff` | The round body is found in solids that go into each other; where several outer skins overlap, it follows the outermost | `round_body.py` |
| `cdbdda24` | A long straight edge is judged along its whole length, no longer at its middle | `mesh_estimate.py`, `small_roundings.py` |
| `ee6ac1bd` | The round body is found in fine meshes with large, evenly spread fins | `round_body.py` |
| `31a7bc50` | A boat tail or nose cone a little wider than the tube it goes into | `round_body.py` |
| `b763b246` | The round body is found beside one large wing and with one to three fins | `round_body.py` |
| `ababc8cf` | Looks in the plane of a wing, and rays that pass beside the foot of a fin, no longer hang on rounding | `mesh_estimate.py` |
| `d897b763` | With GHOST's round body, edges between irregular triangles of the round skin no longer count | `mesh_estimate.py`, `round_body.py` |

All under `GRIM_Backend/po/calculation/`. Most useful are bodies of a kind that my tests didn't have: other noses, tails, steps and flares, wings off the middle, fins of different sizes, an axis beside the mesh's origin, other meshers, millimeters and feet.

## Part 2: a table to go by

For a finned vehicle 84 to 100 in long at 6 and 10 GHz: in which directions and polarizations can a **single look** be used, where only an **average over a sector**, and where neither?

- **Methods:** PO alone, and PO with GHOST's round body. In a script both are `estimate_body_from_mesh(…)`, the second with `round_body=True`.
- **Bodies:** the four [drawings](https://github.com/14cole/20261028_GRIM/tree/claude/pensive-thompson-qgtjro/orchestration/reviews/accuracy_goal/drawings) and the body with seven fins of your trial. Mesh them as GRIM's guide says, with your own mesher or with [`meshes.py`](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/accuracy_goal/by_frequency/meshes.py):

  | Mesh | Longest side | Angle of a side on a curve | Shortest side | Sides around the body |
  |---|---|---|---|---|
  | PO at 6 GHz | 0.5 in | 3° | 0.15 in | 60 |
  | PO at 10 GHz, and with GHOST's round body at 6 GHz | 0.45 in | 2.5° | 0.1 in | 72 |
  | With GHOST's round body at 10 GHz | 0.3 in | 1.75° | 0.07 in | 103 |

- **Looks:** the 724 directions of your trial, VV and HH.
- **Skins:** bare metal, and coated all over with `GRIM_Backend/po/example/magnetic_100mil.csv`.
- **Solutions to compare with:** [`reviews/po_6_to_10_ghz`](https://github.com/14cole/20261028_GRIM/tree/claude/pensive-thompson-qgtjro/orchestration/reviews/po_6_to_10_ghz) on my branch. On 2027-01-02 those in bare metal at 6 GHz are being replaced by better ones, and two at 10 GHz follow. The page there says which are in place, so fetch the branch again before you compare. For the seven fins at 6 GHz there is [`pec_6.npz`](https://github.com/14cole/20261028_GRIM/tree/claude/pensive-thompson-qgtjro/orchestration/reviews/codex_full_wave/one_mirror). All of them come from the equations of GRIM's **Full wave**, run by a script of mine in the parts between the mirror planes. Check one at 6 GHz with your full-wave solver, with finer triangles along the sharp edges and `near_tolerance=0.01`. With its usual three points in each triangle for distant pairs it has an error of its own near the nose ([cause 1 on this page](../reviews/full_wave_long_bodies/README.md)). Where a solution is missing when you need it, make it yourself or leave the case out and say so.

**What to tell,** for each method, frequency, skin and polarization, by elevation (0, 10, 20 and 30 degrees) and by angle from the nose in steps of 30 degrees:

- the share of the looks at -40 dBsm or more that are within 3 dB, and how far the worst tenth is off;
- how far averages of the power over 5, 10 and 30 degrees of azimuth are off;
- both again by the level that the method itself gives, in steps of 5 dB, over all directions together. Its user sees that level and not the true one, so a rule such as "PO is right where it says X dBsm or more" may serve better than a table by direction. Say which of the two holds better on the fifth vehicle;
- the verdict: **single looks** (at least 90% of them within 3 dB), **averages** over so many degrees (at least 90% of them within 3 dB), or **neither**.

The table has to hold for a vehicle that it wasn't made from: make it from four, and see whether it is right on the fifth. Say plainly where it isn't.

I measure the same with scripts of my own, and my numbers won't be on my branch before yours are in. Two separate counts are worth more than one.

## The end

- `PO_6_TO_10/REPORT.md`: first the table in one screen, then for each vehicle one picture of level and difference over azimuth at elevation 0 and 6 GHz, then part 1 with every fault that you could make happen, its smallest case and the exact answer beside it. "No fault found" with a list of what was tried is a good result, too.
- One short comment with the link on [issue 81](https://github.com/14cole/20261028_GRIM/issues/81). No further rounds, no new methods, and no blends of solvers. What GRIM's guide says about it in the end is the owner's decision.
