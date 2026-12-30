# R5 · A ray that clears a slot at one height can hit it at the next

**Adding either 1.1 or 7 GHz changed 3.387 GHz VV by +11.538 dB in the submitted code. Testing visibility separately at each height restored the standalone result across all 1,728 comparisons, including the six selected repeats over 3 dB.**

[Proposed diff](slot.patch) · [All levels and signed changes](evidence/levels.csv) · [Cases and polarizations](evidence/summary.csv) · [Depth counts](evidence/depth.csv) · [Costs](evidence/timing.csv) · [Isolated ray](evidence/rays.csv) · [Complex field control](evidence/isolation.csv)

This is a second frequency-list defect on [47475c63](https://github.com/14cole/20261028_GRIM/tree/47475c6356cc33a910cb4a419c90cafe2df011e0), separate from the [contact search](../R3). Codex built the external comparisons and trial. No GRIM file is edited. Each reference uses the same mesh and target frequency alone. A list change should have exactly zero effect, with 0.000001 dB tolerance for numerical noise. The absolute physical uncertainty of both estimates is unknown.

## Cause and isolation

[MeshBody._some](https://github.com/14cole/20261028_GRIM/blob/47475c6356cc33a910cb4a419c90cafe2df011e0/GRIM_Backend/po/calculation/mesh_estimate.py#L1178-L1189) tests a hidden ray at successively greater low-step heights. Once the ray escapes, every higher step inherits that answer. A narrow opening breaks this assumption.

At the selected 3.387 GHz sample the sole active step height is 5.0015625 mm. Adding 7 GHz or 1.1 GHz introduces a second height of 3.0078125 mm. The new height has **zero weight** at 3.387 GHz. Yet the solver now sees through the slot and stops checking before it reaches 5.0015625 mm. The lower frequency can trigger this too, because the step calculation uses the total length above each height to decide which steps are long enough.

The [ray replay](trace.py) finds one contributing edge piece at 15° azimuth, 9° elevation with the problematic visibility sequence. Its center is (−3.333, 0, 0) mm, length 6.667 mm and weight one. The original ray is blocked, the ray raised by 1.01 times the smaller height is clear and the higher ray is blocked again. Using the grouped edges and deleting **only the height with zero target weight** restores both complex standalone fields to within 10⁻¹² m. Keeping the whole group and applying the trial gives the same result. This isolates a visibility error even when the target field is evaluated at one frequency.

The [trial](slot.py) retains every initially hidden ray for all candidate lifts, groups identical visibility patterns and weights those patterns by their own interpolation shares. It changes one method outside the application. Its extra visibility table uses one Boolean per hidden ray per lift, plus grouping workspace. The index is widened from one to four bytes per look and edge. A large mesh with many lifts may pay more in time and memory.

## Geometry and base test

The [pilot](slot.py) has seven closed PEC prisms, 84 triangles. All dimensions below are mm. The first prism spans x = −100 to 0, y = 0 to 150 and z = −50 to 0. At x = 15 to 17 across the same width, two blockers extend from −35 to +30 in z with a 2 mm horizontal slot centered at z = 3 + 16 tan(10°). Two touching prism pairs supply the steps. Each pair spans x = −150 to −50, with a joint at −100 and bottom z = −50. Their tops are at 0 on the left and +5 or +3 on the right. Their y intervals are 200 to 350 and −200 to −50, respectively. This constructed assembly separates the two step heights from the edge under test.

All cuts use one bounce and one worker. Azimuth runs from 0° through 355° every 5° from +x toward +y. Elevation increases up from the waterline. Each cut has 72 VV and 72 HH levels. Signed change is batch minus standalone. Depth is below the standalone sampled peak of the corresponding cut at that frequency, elevation and polarization. The [base test](replay.py) adds 7 GHz to 3.4 GHz. The largest change on the pilot was +1.619 dB at 15°/9° VV, −49.119 to −47.501 dBsm, 47.090 dB down.

| Case | Center x / width / half gap, mm | Elevation | Submitted above tolerance | Largest absolute shift, dB |
|---|---|---:|---:|---:|
| Pilot | 16 / 150 / 1 | 9° | 30/144 | 1.619 |
| Upper blocker removed, 72 triangles | 16 / 150 / open | 9° | 0/144 | 0 |
| Both steps 5 mm | 16 / 150 / 1 | 9° | 0/144 | 0 |
| A | 14 / 130 / 0.8 | 9° | 20/144 | 0.229 |
| B | 24 / 178 / 1.1 | 10° | 16/144 | 0.187 |
| C | 31 / 200 / 0.7 | 11° | 4/144 | 0.119 |

Cases A–C change the prism width and blocker position and use the same formula for the slot center. A and C reverse the diagonals. These three held-out configurations had 40/432 changes over tolerance. No base comparison exceeded 3 dB. All 70 changes disappeared with the trial. At A, 345°/9° VV, −30.815 became −31.044 dBsm (−0.229 dB, 28.943 dB down). At B, 290°/10° HH, −20.590 became −20.403 dBsm (+0.187 dB, 20.413 dB down).

![Base level and change cuts](evidence/base.png)

## Selecting a weak look and checking it independently

After the 3.4 GHz pilot, I scanned [101 frequencies](evidence/search.csv) from 3.350 through 3.450 GHz by 1 MHz at 15°/9° in both polarizations and repeated that list with 7 GHz added. Twelve of 202 changes exceeded 3 dB. The largest was the 3.387 GHz VV minimum. I then repeated it **alone** and in the separate [lists and meshes](selected.py) below. This is an intentionally selected stress case. The six repeats are correlated.

![Selection sweep](evidence/search.png)

| 3.387 GHz VV at 9° elevation | Azimuth | Triangles | Alone dBsm | Grouped dBsm | Δ dB | Depth dB |
|---|---:|---:|---:|---:|---:|---:|
| Add 7 GHz | 15° | 84 | −66.990 | −55.452 | +11.538 | 65.021 |
| Add 1.1 GHz | 15° | 84 | −66.990 | −55.452 | +11.538 | 65.021 |
| Add 1.1, 2.5, 7 and 9.6 GHz | 15° | 84 | −66.990 | −55.452 | +11.538 | 65.021 |
| Reflect y, add 7 GHz | 345° | 84 | −66.990 | −55.452 | +11.538 | 65.021 |
| Reverse diagonals, add 7 GHz | 15° | 84 | −62.519 | −54.198 | +8.322 | 60.552 |
| Quarter each triangle, add 7 GHz | 15° | 336 | −59.224 | −53.167 | +6.057 | 57.255 |

There were 180 shifts above tolerance on these 864 samples, including one VV change above 3 dB in each cut. The 3 dB counts by successive 10 dB bands were 0/162, 0/275, 0/368, 0/34, 0/14, 1/6 and 5/5. All 180 shifts disappeared with the trial, with no 3 dB losses. The standalone level changes when the mesh changes. This trial leaves that separate sensitivity in place.

![Selected levels and signed changes](evidence/selected.png)

## What changes in a single-frequency run

At 5 GHz the two interpolation rungs alone select the two lifts, with weights 0.119784 and 0.880216 in the pilot. Testing both heights independently changed [70 of 864 standalone values](evidence/standalone.csv) across the six base geometries. The largest shift was +0.715 dB at 335°/9° VV, −37.804 to −37.089 dBsm, 37.071 dB down. No standalone change exceeded 3 dB in [any depth band](evidence/standalone_depth.csv). This is a change of model output with no independent physical comparison. The standalone 3.4 and 3.387 GHz levels were unchanged throughout the two primary sets.

![Single-frequency control](evidence/standalone.png)

## Cost and reproduction

Each row covers 12 geometry and field calls, in a fresh process per suite and method. The [timings](evidence/timing.csv) include mesh preparation through field conversion. Wall time varied on this shared Linux host. Peak process memory was similar for these small meshes. These single runs cannot establish a speedup or predict memory cost on a full vehicle.

| Set | Method | CPU s | Wall s | Peak MiB |
|---|---|---:|---:|---:|
| Base | Submitted | 11.34 | 30.43 | 108.70 |
| Base | Independent heights | 12.49 | 24.06 | 108.02 |
| Base | Independent heights and [R3 probe](../R3/probe.patch) | 17.99 | 45.87 | 107.18 |
| Selected | Submitted | 12.51 | 13.26 | 106.99 |
| Selected | Independent heights | 10.73 | 10.77 | 107.63 |
| Selected | Both | 17.20 | 17.26 | 107.32 |

With both experimental changes, [all 7,776 R3 comparisons](evidence/cross_levels.csv) retained frequency-list invariance. Standalone values moved by at most 4 × 10⁻¹⁵ dB relative to R3 alone. The [strict regression suite](evidence/strict/observations.json) still passed 9 of 15 tests. Edge detection, mixed metal, transfer, diagonals, mirror and turn failed as before.

I recommend testing each active height independently and retaining the slot as a regression. This restores repeatability on the tested geometries. The changed 5 GHz standalone values need a physical reference before drawing conclusions about accuracy.

From the review branch root, use Linux, Git, the GRIM Python dependencies, NumPy, pandas and Matplotlib 3.7 or newer. The runner archives the specified submission into temporary storage, normalizes line endings in the temporary source for the visibility diff, and substitutes the modified method in memory. It uses the previous R3 evidence for comparison.

```bash
bash PO_REVIEW_5/R5/run.sh
```

To check the stored data alone, run `python -B PO_REVIEW_5/R5/check.py`.
