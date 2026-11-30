# Two-conductor gap challenge and the refused twin

**Stop the proposed precise-field qualification.** At 4.4 GHz the controller’s P2/P3 check actually published a third-order TE field with error `1.27347166e-3` at target `1e-3`. Tightening only the maximum complex-change tolerance to `0.8e-3`, or tightening **all six** limits to 80%, published the same two complex fields bit-for-bit through the untouched public entry. All runs used both polarizations, 180 monostatic angles and the default requested refinement factor 1.5. Here the independently converged Nyström and GHOST Galerkin references disagree by only `5.65e-7` of peak over both channels. The largest difference among that comparison and both codes’ separate refinements is `1.63e-6`, well within the preregistered `0.2t = 2e-4` limit. This frequency was predefined in the mechanism scan after observing the difficulty at 4 GHz. The new trapezoid geometries and the twin comparison are distinguished below.

## Falsification on the upper side of the slot response

Unchanged Claude twin rectangles, 0.3 mm gap, 20 input points per wavelength, under `research_small_job_p3=True`. Both orders used the same 146 physical panels. P2 had 292 nodes and P3 had 438. The native quality gate passed, condition estimate 40,032. The candidate explicitly reported `strategy=submitted_p2_p3` and degree 3. TE fine-field discrepancy was `1.27347166e-3`, TM `2.07465226e-5`, each normalized to the peak of its own complex reference field. The second qualified reference implementation also places TE outside the target. Pass/fail is separated from uncertainty by over two orders of magnitude. A second, untouched ordinary public request as well as the two actual tightened-policy requests reproduced both arrays exactly. No further candidate screening was launched after this result. The verification runs and outstanding reference checks completed.

| Mesh comparison in production | Measured | 80% of six-limit policy |
|---|---:|---:|
| Maximum complex change / peak | 0.0007773082 | 0.0008 |
| RMS complex change / peak | 0.0003639524 | 0.0004 |
| Maximum smoothed dB change | 0.0619488 dB | 0.08 dB |
| RMS smoothed dB change | 0.0135595 dB | 0.016 dB |
| Maximum phase change | 0.713263° | 0.8° |
| RMS phase change | 0.129243° | 0.16° |

A qualified convergence indicator of `7.77e-4` can coexist with an actual fine-field discrepancy of `1.27e-3`, a ratio of 1.64 here. The number 1.64 is an observed ratio on this input. Threshold selection from an observed maximum would require new independent evidence. Preserve this case as a regression for a field-accuracy claim. See `verify_witness.py`, `witness.json`, `scan/B4.4/`, and `witness/`.

## Why the original twin was refused and how it can be served

The 4 GHz 20 PPW twin’s P2 and P3 fields changed by **2.6784% TE** but only **0.002912% TM**. Both discretizations passed their linear quality checks (condition estimates 72,931 and 136,810). The returned mesh comparison correctly refused. Against the independently resolved 4 GHz reference, that unqualified P3 candidate was `9.392e-3` TE wrong (P2 `3.621e-2`). On Codex’s 0.24 mm gap at 3 GHz and the same PPW the corresponding TE change was `6.256e-4` and true P3 error `1.725e-4`. That pair passed `1e-3` and refused `1e-4`. These two inputs differ in overlap, geometry and frequency in addition to gap width.

The twin faces overlap for 35 mm, about 0.467 free-space wavelengths at 4 GHz. The old 0.24 mm fixture overlaps for 41 mm, about 0.410 wavelengths at 3 GHz. Independent physical-trace solves show that the peak TE field on the twin’s opposing surfaces reached 52 times the incident amplitude at 4 GHz. On the old 3 GHz shape it was 8.15 times. Changing **only frequency** on the twin while retaining its 20 PPW input produced the following scan. The maximum on-wall trace is over both facing walls within their common overlap and all 180 incidences. The strongest measured response at 4.1 GHz was 93.6 times incident on the initial reference and 93.1 times on a finer reference. These measurements support strong resonant enhancement in the narrow slot. They do not locate a complex pole or isolate frequency from every other mechanism in the two different original bodies.

| Twin GHz | Facing TE field / incident, initial scan | Mesh-to-mesh maximum TE change | Published at `1e-3` |
|---:|---:|---:|---|
| 3.0 | 4.03 | 0.000136 | yes, accurate |
| 3.5 | 6.96 | 0.000611 | yes, accurate |
| 3.8 | 16.1 | 0.002609 | refused |
| 3.9 | 25.2 | 0.006400 | refused |
| 4.0 | 52.3 | 0.026784 | refused |
| 4.1 | 93.6 | 0.114835 | refused |
| 4.2 | 36.2 | 0.004682 | refused |
| 4.4 | 14.9 | 0.000777 | **yes, outside target** |
| 4.7 | 7.91 | 0.000148 | yes, accurate |

At 4 GHz the twin **can** be served with both channels and all native quality gates. We preserved each boundary, added breaks at the opposing tips’ projections on both faces, gave the resulting spans a wavelength bound and refined them dyadically toward each end. On the λ/12, six-layer mesh P2 and P3 both had 261 panels. The pair change was `9.889e-5` TE / `2.597e-7` TM. It passed `1e-4` and returned P3 with discrepancies `1.669e-6` TE / `1.239e-8` TM. The stronger λ/20, seven-layer mesh used 340 panels and reduced the measured TE change to `2.581e-5`. Its actual TE/TM discrepancies were `3.61e-7 / 2.97e-10`, relative to the specified reference. At 4 GHz that reference carries empirical uncertainty up to `4.77e-6`; sub-uncertainty differences are not continuum truth to the printed digits. The original Claude 4 GHz reference fields were within `1.12e-5` TE and `8.86e-8` TM of the new Nyström reference.

Two interventions isolate the role of the facing tips. At λ/12 and six layers, retaining the same exterior vertices but omitting the projections produced a 240-panel mesh with P2/P3 TE difference `1.158e-2`, and P3 TE error `3.156e-3`. In the close size-matched control we retained **261 actual panels** and displaced the locations receiving the graded clusters 1.2 mm along the two facing edges. TE mesh change rose to `2.546e-4`, causing refusal; actual P3 error was `3.29e-5`. At λ/20 and seven layers the same-count control retained 340 actual panels and also changed a pass into refusal. This explains why adding progressively more panels solely at a shape’s own vertices can fail to resolve an interaction with the opposite edge.

## Withheld gap fixtures and counts

`PLAN.md` defines the independent slanted quadrilaterals at 3.2 GHz and spacings 0.10, 0.50 and 1.00 mm. Their common parallel span is 16 mm, approximately 0.171 wavelength. Each independent Nyström reference includes both disconnected components, with a second refined GHOST P3 mesh family. No phase or scale alignment was applied. The maximum normalized mesh/reference spread was `6.12e-7`, `6.33e-7`, `6.58e-7` respectively. The old 0.24 mm input at 3 GHz gave `1.63e-7`. These are empirical refinement and two-implementation discrepancies. They meet the stipulated reference budget at both targets.

| Primary geometry group | Attempts | Correct publications | Wrong publications | Refusals |
|---|---:|---:|---:|---:|
| New three gap widths, `1e-3` | 15 | 15 | 0 | 0 |
| Same, `1e-4` | 15 | 9 | 0 | 6 |
| Claude twin 4 GHz, both targets | 10 | 5 | 0 | 5 |
| Previous 0.24 mm / 3 GHz gap, both targets | 4 | 2 | 0 | 2 |

The independent 30 jobs comprise two ordinary input densities (9 and 20 PPW) and three feature-aligned mesh designs per width and policy. The four original-twin successful tests at the two finer mesh settings and the coarser `1e-3` success are for deliberately amended meshes; the ordinary inputs still refused. In the supplementary nine-frequency scan, four results were published and one was outside budget. One 4 GHz refusal duplicates a primary configuration. All six shifted/unaligned spacing ablations were refused. Across those **58 distinct configurations**, there were 34 correct publications, one wrong publication, and 23 refusals. Untouched replays, tighter witness-confirmation runs and timing repeats are counted separately. The study describes selected geometries, not a typical user error rate.

## Methods, files, and costs

`reference.py` solves the exterior TE and TM physical-trace equations on the union of both closed loops. The independent direct Nyström code uses Gauss collocation, special near and singular integration, exterior Helmholtz kernels and direct far-field radiation. It shares no mesh assembly, field evaluation or linear-system implementation with the candidate, apart from using common scientific libraries. `native.py` uses shipping GHOST Galerkin, including its distinct mesh, assembly and radiation paths. The reference GHOST code ran with the discrete quality gates enforced. Input `.geo`, both raw angle fields, per-run wall/RSS and per-order records are in `references/`, `runs/`, `scan/`, `ablate/`, `replay/`, `witness/`, and `clocks/`. Refused solver pairs may have diagnostic `*_fine_*` arrays which were never published. `summary.json`, `results.json`, and `witness.json` are recomputable from these files. An observed reference-difference margin is reported explicitly. The production solver and both independent reference implementations use finite precision.

The individual solver timers start at geometry parsing and stop at the end of the public solve, after imports. `replay.py` measures seven untouched jobs, with parent clocks including imports through exit, and verifies exact equality against the observed path. Those clocks were collected while other experiments shared the assigned CPU. `clocks.py` then measured the most important complete jobs in forward/reverse order in separate clean children with no other gap experiment running on that CPU. Costs of both accepted and refused examples are retained in `clocks/*/host.json` and `clocks.log`; one Linux host with a four-core cgroup, no Windows or physical 32 GB desktop.

At 4 GHz the unmodified twin B refusal took 3.08 and 2.95 s (about 108 MiB). The accepted 261-panel aligned job took 5.64 and 5.14 s (about 147 MiB). At 4.4 GHz the incorrect publication cost 2.64 and 2.77 s (about 114 MiB).

Set `BASE` to the clean shipping checkout at `0ebf027` and `PROTOTYPE` to the research controller checkout. The independent quadrature code is included locally. Run in a fresh copy because several launchers preserve existing records. Original cores used CPU 3, configurable with `CPU`.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
bash sweep_refs.sh
bash galrefs.sh "$BASE"
bash extra_refs.sh "$BASE"
bash run_policy.sh "$PROTOTYPE"
bash frequency.sh "$PROTOTYPE"
python scan_check.py "$PROTOTYPE"
bash ablate.sh "$PROTOTYPE"
bash witness.sh "$PROTOTYPE"
python replay.py "$PROTOTYPE"
python clocks.py "$PROTOTYPE"
python score.py > summary.json
python tables.py > results.json
python verify_witness.py > witness.json
```
