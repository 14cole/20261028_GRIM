# R2 · Automated regression tests for the six Round 2 findings

**GRIM c7edff98 fails eight acceptance tests across six findings, with all seven controls passing.** The eight include separate checks for turning, mirroring and flipping diagonals. The largest change was +9.615 dB when the mesh and radar turned together.

## Run from the review checkout

Use a Python environment with the GRIM dependencies. This is the acceptance command for a future fix.

```sh
python -B PO_REVIEW_3/R2/run.py
```

Exit 0 requires all 15 passes. A completed run with a failed acceptance criterion returns 1. An invalid run detected by the runner, including a failed control, missing test or unexpected test exception, returns 2. Every check prints its own status. For a separate application checkout, set `GRIM_ROOT` to its absolute path before running. The runner checks where the GRIM and GHOST modules loaded from. The test meshes remain in the review checkout.

To audit the known failures and regenerate the report in a new directory, run

```sh
python -B PO_REVIEW_3/R2/run.py --baseline --write R2-results
```

**Baseline exit 0 means the same eight named failures reproduced and all seven controls passed.** A fix changes this result. The baseline compares the set of failures only. Use the [observations](evidence/observations.json) and [per-look data](evidence/levels.csv) to track changes in magnitude. Omit `--write R2-results` to avoid creating a report.

The baseline took about 31 s with a single worker on Linux, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8 and PySide6 6.11.1. The offscreen Qt plugin can print harmless `propagateSizeHints` notices. [The tests](regressions.py) use temporary solver files and Qt settings. They require no display or network access.

## What each failure means

1. **Round outline.** In [R11](../../PO_REVIEW_2/R11), cases 52 and 372 each have 768 triangles. Compare the maximum radius returned by `_round_body_of` with the generator's cylinder radius, excluding attachments. The 1% diagnostic screen catches 54.346 → 110.840 mm (+103.95%) and 48.967 → 100.250 mm (+104.73%). Control 0 has 560 triangles and returns 58.335 mm as expected.
2. **Joint between solids.** The [R8 two-box fixture](../../PO_REVIEW_2/R8/JOINT.md) has 24 triangles and a step of 8.835 mm. Compare 3.4 GHz alone with the same frequency in [1, 3.4] GHz. Bare metal, one bounce, file-level `estimate_body_from_mesh`. The two calls should agree within 0.000001 dB. Controls at 8.830 and 8.840 mm agree within 0.000000000001 dB.
3. **Missing edge.** Check that two original incident faces meet at a right angle, then find their common tip segment in `MeshShape.edges` in either orientation. Endpoint tolerance is one millionth of mesh length per coordinate. Cases 39, 787 and 851 (840, 1,274 and 1,120 triangles) each lose one of 6, 10 and 16 checked segments respectively. Control 0 retains 8/8. This checks the raw classification before visibility and wavelength weighting. The outline and edge checks alone establish no dB error.
4. **Turn, mirror and diagonals.** Three independent tests use bare metal, automatic bounces, `MeshBody.fields` and the radar polarization basis. Each allows at most 3 dB movement per sample. For R11 mesh 39, rotate about +z by 33° and advance azimuth by 33°, or negate x and use 180° minus azimuth. For [the example mesh](../../GRIM_Backend/po/example/rocket.exo), convert inches to meters and flip 1,082 disjoint diagonals inside convex coplanar quadrilaterals. Check closure, surface area and signed volume. Controls wrap azimuth by 360° and flip six diagonals on a 12-triangle box. Both pass within 0.000001 dB.
5. **Six-file Plotting transfer.** The [five-slot limit and oldest-first replacement](../../GRIM_Backend/po/runs.py#L391-L409) are intentional. The acceptance criterion addresses the risk of silently displacing an earlier comparison. With no consent to replace a file, the first five should stay selected whether or not the sixth is accepted. The test opens real solver results in a new window, checks the rows and clicks **Show in Plotting**. Five requested files yield all ten expected VV and HH curves. Requesting six yields only files **2–6**, with no modal prompt. The displacement occurs in PO Solver. Plotting receives the checked set correctly and all six source files survive.
6. **Mixed zero impedance.** On a 190 × 140 × 60 mm box, compare a constant 100 + 80i Ω file against a file changing only the 1 GHz row to zero. The other rows at 1.018 and 10 GHz have identical inputs. One bounce, 12 triangles, file-level solve. The 0.009591 dB change fails the 0.000001 dB independence test and stays well below 3 dB. The controls compare an all-zero file and the mixed zero row against bare metal and confirm that the coated output differs from bare metal.

The Plotting test makes six distinct 12-triangle boxes of size 190 × 140 mm and height 60 through 115 mm in 11 mm steps. Each bare-metal file uses one bounce, 3 GHz, elevation 13° and azimuths 0° through 330° by 30°. Curve identities come from matching plotted levels to the saved complex fields within 0.00001 dB. Each pair differs by more than 0.001 dB at one or more angles. The test independently checks the Plotting table row count and both curves per retained file.

## Largest differences

Codex built the comparison tests and controls outside GRIM. The expected physical change is exactly 0 dB for the unchanged looks. Absolute electromagnetic error of either PO run is unknown. These are repeatability checks on selected cases, with no estimate of failure rates on other designs. The 3 dB tolerance on transformations measures numerical sensitivity. The tighter frequency checks test independence of separate inputs.

| Test | Triangles | GHz | Base az / el | Pol | Base dBsm | Test dBsm | Test − base dB | Below peak dB | Over 3 dB VV | Over 3 dB HH |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|---:|
| Joint | 24 | 3.4 | 144° / 40° | HH | −55.1747 | −60.7598 | −5.5851 | 42.452 | 2/12 | 1/12 |
| Turn | 840 | 10 | 79.5° / 13° | VV | −49.1662 | −39.5511 | +9.6151 | 44.481 | 2/6 | 0/6 |
| Mirror | 840 | 10 | 79.5° / 13° | VV | −49.1662 | −55.9913 | −6.8251 | 44.481 | 1/6 | 0/6 |
| Flip | 3,664 | 10 | 270° / 60° | VV | −36.8392 | −30.2069 | +6.6323 | 50.781 | 3/11 | 1/11 |
| Mixed | 12 | 1.018 | 20° / 0° | VV | −26.59669 | −26.60628 | −0.00959 | 4.164 | 0/16 | 0/16 |

The mixed counts cover both unchanged frequencies. Each depth uses the maximum base level over that test's sampled azimuths at the same frequency, elevation and polarization. [All 238 comparisons](evidence/levels.csv) include controls. [Counts by depth](evidence/depth.csv) use 10 dB intervals including the lower bound. No weak samples were removed. The ten changes over 3 dB include three at 20–30 dB, six at 40–50 dB and one at 50–60 dB below the sampled peak.

![Joint and mixed impedance levels and signed changes by azimuth](evidence/frequency.png)

![Turn, mirror and diagonal levels and signed changes by azimuth](evidence/motion.png)
