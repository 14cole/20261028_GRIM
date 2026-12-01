# Can we skip requested frequencies within a fresh solve?

The test rejects this particular adaptive interpolation rule as a default. It achieved a substantial measured speedup on a smooth frequency response. The same rule silently missed large changes on two independent examples. One counterexample has constant constitutive properties.

## Ordinary and adversarial jobs

The precommitted rule in PLAN.md fits the complex monostatic amplitude, separately at each angle and polarization, on five frequencies and verifies two more before accepting the interval. On a failure it bisects and charges the checks on both sides. Each public GHOST job uses the submitted geometry, fixed P1 Dense, strict solver checks, 180 directions on [0°, 360°), and 65 evenly spaced requested frequencies. The reference solves all 65 frequencies directly using identical options. Meshes may differ between tones as shipping chooses the panel count. TE and TM errors below are maxima over frequencies of the largest absolute complex difference at any angle, normalized by the reference peak at that frequency and polarization. These comparisons isolate the error from skipping frequencies.

| Input, GHz | Direct frequencies at 1e-3 | TE / TM error | Direct frequencies at 1e-4 | TE / TM error |
|---|---:|---|---:|---|
| Notched PEC, 4–4.8 | 7 | 2.17e-4 / 8.90e-5 | 13 | 7.44e-6 / 2.79e-6 |
| Gap between conductors, 4–4.8 | 41 | 8.86e-5 / 4.07e-7 | 49 | 8.96e-6 / 4.02e-7 |
| Same notch, 2–15 | 65 | 0 / 0 | 65 | 0 / 0 |
| Polygon, narrow tabulated material feature, 4–4.8 | 7 | **0.820 / 1.544** | 13 | **0.820 / 1.544** |

All four 1e-3 cases used fresh calls to the public solver at the selected frequencies, including retries. All directly acquired field rows were identical to the matching full job. The 1e-4 results replayed the same decision rule against the stored direct arrays. Replay time is excluded. Other jobs ran on this shared Linux host. For timing, the narrow-band notch was repeated in three alternating fresh, single-thread process pairs pinned to one core. Full-job medians were **8.78 → 1.56 s** and **123.0 → 96.3 MiB**. Wall ranges were 8.40–8.81 s and 1.53–1.91 s. The clock includes imports, geometry preparation, both channels, assembling and solving at each sampled tone, solver checks and writing all requested complex fields. It begins immediately after interpreter startup. Some preliminary records predate CPU-clock instrumentation.

## A physical resonance without a material-table feature

The narrow table feature at 4.3625 GHz suggests adding all table knots. That still leaves geometric resonances. The separate analytic challenge scans dielectric cylinders with constant permittivity. An initial 135-shape/medium scan on a fixed 4–4.8 GHz grid found no greater-than-twofold target miss. A second, explicitly targeted search aligned successive cylinder modes with an unchecked requested tone on a 65-frequency grid spaced by 1 MHz. A cylinder of radius 30 mm and relative permittivity 16 reaches its ninth azimuthal TE mode at **5.269952144286 GHz**. The two independent check positions on the accepted half-band showed a maximum discrepancy of **1.35e-4**, below the 2.5e-4 guard. At the requested resonant tone the interpolation missed **1.080 times the direct amplitude magnitude**. The controller sampled 13 frequencies. Rotational invariance makes every monostatic angle equivalent on this deliberately analytic counterexample.

The cylindrical series at the stored inputs agrees with a separate 50-decimal evaluation to 1.91e-9 TE and 6.29e-15 TM. More terms changed no reported digits. The analytic power also agrees with GHOST's reference implementation to 1.38e-8 at the tuned TE mode. This adversarial alignment establishes the existence of a failure. It does not measure its incidence in everyday sweeps. Exact-row checks performed only at solved frequencies cannot cover a skipped resonance.

## Reproduction

Set ROOT to the repository checkout at 3087561 and run from this directory. The file `results/summary.json` is regenerated from all stored arrays, with no solve required.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python score_jobs.py results
python run.py "$ROOT" notch 4 4.8 all /tmp/notch_all
python run.py "$ROOT" notch 4 4.8 candidate /tmp/notch_candidate
python run.py "$ROOT" notch 4 4.8 candidate /tmp/notch_tight --target 1e-4 --replay /tmp/notch_all.npz
python cylinder_challenge.py /tmp/cylinder "$ROOT"
python cylinder_mode.py /tmp/cylinder "$ROOT"
python verify_mode.py /tmp/cylinder
```

Use geometry slot or tabulated on 4–4.8 and notch on 2–15 to regenerate the other rows. The three literal polygons, the material table, full complex-angle fields for all four direct/candidate pairs, tight-policy replays, decision histories and repeat process records accompany this note. The controller uses only solutions from the current job. The operation tested here is distinct from interpolating the far-interaction coefficients and still solving each requested frequency, which is addressed in ../literature/REPORT.md.
