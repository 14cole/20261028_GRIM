# R3 · The grazing zero did not transfer to the finite wing

**Reject this extrapolation for the tested solid wings.** It lost 20 net VV passes at 1 GHz and exchanged 12 gains for 12 losses at 3 GHz.

I wrote the [symmetry argument](independent.md) before reading [A third idea](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/PO_thin_edges/README.md) (file blob `9b677827a9167bd074e9b028f11e318b94e10cea`). For a zero-thickness PEC screen in the body's mirror plane, the VV *increment* over the bare body vanishes quadratically or faster at grazing, regardless of sweep and finite span. The trial used complex PO differences at 5° and 10° to fit a quadratic in sin²(elevation) with zero constant term. Add this to bare-body PO. Score only 0°, 2° and 8°. There is no coefficient fitted to a reference. HH is unchanged.

The other trial uses the half-plane current transition on both skins and a squared current difference at the rear. A quadratic zero is compatible with the limiting small-angle behavior of a squared transition that vanishes linearly. This symmetry test constrains an entire scattered increment and leaves the coefficient undetermined. It cannot establish the half-plane coefficient, particularly on a finite-thickness wing. The linked results are the other session's strip and disk tests. No apples-to-apples run of their prescription on this pair is claimed.

## Test and outcome

Round 1's closed 0.64 m PEC body with two swept wings and its matching bare surface. The wing is 18.73 mm thick, about 0.062 and 0.187 wavelengths here. It occupies finite volume. This is an adverse check of the screen assumption. The two public PO calls at c7edff98 used 624 and 480 triangles, automatic bounces, one worker, frequencies 1 and 3 GHz in the same call, azimuths 0–348° every 12° and elevations above the waterline. The [external Codex EFIE](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/core) used 2,496 → 5,616 wing-body triangles. The 1,920-triangle bare EFIE is a supplementary diagnostic. Mesh movement ≤0.5 dB screens the whole wing reference and does not bound absolute uncertainty. Depth is below the maximum over azimuth at fixed frequency, elevation and polarization.

| Frequency | Pol | Screened / tested | PO misses >3 dB | Trial misses | Recovered | Lost |
|---|---|---:|---:|---:|---:|---:|
| 1 GHz | VV | 90/90 | 32 | 52 | 2 | 22 |
| 3 GHz | VV | 90/90 | 44 | 44 | 12 | 12 |
| 1 GHz | HH | 90/90 | 62 | 62 | 0 | 0 |
| 3 GHz | HH | 78/90 | 52 | 52 | 0 | 0 |

At 1 GHz, 12°/0° VV, EFIE gave −19.977 dBsm, 16.107 below peak, mesh change 0.014 dB. PO gave −18.695 (+1.281) and the trial −15.263 (+4.713). Even substituting the coarse full-wave bare body at zero elevation gives −18.008. The finite wing has a nonzero effect. Evenness in elevation alone does not justify suppressing it.

The additional bare PO call cost 0.90 s and the wing PO call 10.57 s on a shared Linux host. The extra bare array takes 9,600 bytes. The interpolation took about 30 µs per grid, averaged over 1,000 repeats. The timed process included the reference computation, so it does not give isolated trial peak memory. A case without the two anchor elevations would also need those calls. No application changes.

[Every sample including anchors](levels.csv) · [Depth counts](counts.csv) · Run `bash PO_REVIEW_2/prior.sh R3` from the review root or `python PO_REVIEW_2/R3/test.py` for analysis only.

![Levels and residuals](trial.png)
