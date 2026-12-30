# Fixed cubic elements on flush dielectric seams

**Keep both lip vertices on the intact skin.** Fixed P3 with local sizing then met the 3 dB target in all 2,516 samples on these six drawings. One continuous intact top edge missed six HH levels on the 0.1 mm seam, including one within 30 dB of the difference peak. Each single solve passed its numerical quality gate without a mesh certificate.

| Validated signal | HH misses / 1,258 | Worst absolute HH dB | VV misses / 1,258 | Worst absolute VV dB |
|---|---:|---:|---:|---:|
| Fixed, both vertices | 0 | 2.597 | 0 | 0.009989 |
| Fixed, one intact edge | 6 | 4.171 | 0 | 0.010196 |
| Both vertices and extra lip panels | 0 | 0.0215 | 0 | 0.006711 |
| Same grading and exact exterior copy | 0 | 0.0215 | 0 | 0.006711 |

**Recommendation.** Defer a general paired solve for these rectangular seams. First add E at 2.95 GHz to the independent regression set. Keep the two lip marks on intact metal. On both drawings, subdivide terminal panels by thirds toward each lip until the first length is at most width/32 with a 1 micrometer floor. After this local change, copying the exact exterior mesh changed any level by at most 0.00000069 dB. The local rule needs known opening endpoints and width. Smaller panels can worsen conditioning. A different result may follow for fill versus air, other contacts, explicit counts, smaller openings or deeper nulls.

Each run subtracts complex fields before taking levels. The primary reference is a spectral element calculation, checked against an independent boundary integral and aperture mode calculation. Orders 5 to 6 changed levels by at most 0.0123 dB, and 160 to 320 modes by at most 0.0012 dB. The two final references differ by up to 0.0205 dB. That limits what the smallest discrepancies can establish. All 34 pairs use 37 looks at 5° intervals from 0° to 180°, reaching 49.38 dB below peak in HH and only 16.31 dB in VV.

## A bare four-corner rectangle crosses 3 dB

Run `python edge.py` here to re-evaluate the [raw fields](followup/) and [independent references](references.csv) without loading GHOST. The intact metal is 620 × 95 mm. E cuts a 0.1 × 4 mm opening at x = 27 mm on the upper side, filled with relative permittivity 3.1 − 0.09i, relative permeability 1. At 2.95 GHz the HH difference peak is 129.99 dB below the intact peak. Reusing exactly the same filled field while replacing the marked intact top by a single straight edge produces these errors. Percentages give magnitude discrepancies relative to the HH difference peak. The final columns show the same looks when only the named control is applied.

| Angle | Single edge magnitude | Independent magnitude | Error dB | Depth dB | % peak | Single edge, 1.5× density dB | Both vertices dB | Extra lip panels dB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0° | 3.36949e−7 | 2.20751e−7 | +3.673 | 40.834 | 0.478 | +2.377 | +2.597 | +0.0215 |
| 5° | 6.29587e−7 | 4.20778e−7 | +3.500 | 35.231 | 0.859 | +2.283 | +2.597 | +0.0215 |
| 10° | 1.11845e−6 | 7.86900e−7 | +3.054 | 29.794 | 1.364 | +1.992 | +2.597 | +0.0215 |
| 170° | 1.11139e−6 | 7.39434e−7 | +3.539 | 30.335 | 1.531 | +2.029 | +2.597 | +0.0215 |
| 175° | 6.05567e−7 | 3.74631e−7 | +4.171 | 36.240 | 0.950 | +2.249 | +2.597 | +0.0215 |
| 180° | 2.95535e−7 | 1.85463e−7 | +4.047 | 42.347 | 0.453 | +2.076 | +2.597 | +0.0215 |

The single-edge run missed 1 of 1,135 HH samples within 30 dB of the peak and 0 of 1,045 within 20 dB. No sample was disputed by the two independent references.

The boundary method gives +4.151 dB at 175° and +3.034 dB at 10°. Both references flag the same six. The denser single-edge run peaks in error at +2.377 dB at 0°. Keeping the two lip vertices at normal density gives +2.597 dB at worst, at 95° and 0.117 dB below peak, or 34.38% of peak. Extra lip panels give a maximum of 0.0215 dB, with or without exact replay. [Same-angle changes](edge.csv) and [all sensitivity controls](followup.csv) retain signs and both reference comparisons.

Confidence is high for these inputs. Uninstrumented solves reproduced all nominal complex fields bit for bit. Removing the unused dielectric definition from both intact drawings also left them unchanged. Cycling the first input vertex to the same corner changed levels by at most 0.00000075 dB. Inches preserved the failures. The [original GHOST helper](https://github.com/14cole/20261028_GRIM/blob/0d8c82042370d2dd04815b8040811fb09d57171b/tools/GHOST/tests/test_twod_small_bodies.py#L51-L58) retains the two lip vertices, and its [side equality test](https://github.com/14cole/20261028_GRIM/blob/0d8c82042370d2dd04815b8040811fb09d57171b/tools/GHOST/tests/test_twod_small_bodies.py#L183-L207) excludes the top edge. An independently drawn four-corner rectangle contains no marks. GHOST [divides the supplied primitives](https://github.com/14cole/20261028_GRIM/blob/0d8c82042370d2dd04815b8040811fb09d57171b/tools/GHOST/ghost_backend/twod/geometry.py#L2616-L2635), then grades local junctions. The example in NUMERICAL_METHODS.md lines 41–52 uses 3 GHz and reports the top 20 dB. The failure here is at 2.95 GHz and farther below peak.

E 2.95 used 311 filled panels, 298 intact without marks and 300 with them. The symmetric difference between the two directed exterior edge sets shrank from 258 to 8 segments, all on the top face. The denser single-edge run used 453 and 438 panels. The extra lip panels used 342 and 321. Across 34 fixed pairs with both vertices, only the three D exteriors matched exactly. After rounding coordinates to 0.000000001 mm, all mismatches were confined to the upper side.

## The former 512-panel switch

The A broadside HH errors at 2.95 and 2.97 GHz are now +0.425380 and +0.425331 dB with 315 and 316 filled panels respectively. At D 3.02 GHz, VV at 175° is +0.00582 dB, 0.0238% of peak at 9.00 dB down. [Previously archived Automatic](historical.csv) at fa05ec33 gave −0.0046 and +3.664 dB for A and −8.091 dB for D. Across the 34 pairs that older Automatic missed 230 HH and 4 VV samples. The older graded, shared, checked path missed none and differed by at most 0.0217 dB HH and 0.0068 dB VV. These are historical comparisons. The new fixed run bypasses the adaptive switch. We did not rerun Automatic on this pin.

[Inches and denser meshes](perturbations.csv) cover A and E at 3 GHz and D at 3.02 GHz. Inches moved levels by at most 0.00000035 dB. Raising density by 1.5 reduced maximum HH errors from 0.209 to 0.123 dB for A, 2.590 to 1.699 dB for E and 0.519 to 0.4495 dB for D. [The E 2.95 follow-up](FOLLOWUP.md) was registered after seeing the single-edge failure, before its specific controls.

## Complete pair costs

Each timed pair starts a fresh Python process and generates and parses both drawings. It solves both polarizations at 37 looks, checks the solver quality gate and directed edges, subtracts the fields and saves the complex arrays and metadata. Tests ran serially on logical CPU 4 of a Linux Xeon Platinum 8573C VM with one assembly and one BLAS thread, a four-CPU quota and 16 GiB memory. The other numerical jobs were paused. E, A and D ran in turn, each in order fixed then independent lip grading. The first two time columns include interpreter startup, imports and shutdown. The next two cover geometry through saved files. GUI, downstream processing and independent reference generation are excluded.

| Case | Fixed wall s | Lip32 wall s | Fixed backend s | Lip32 backend s | Peak RSS MiB fixed / graded |
|---|---:|---:|---:|---:|---:|
| E 3 GHz | 4.90 | 4.45 | 3.66 | 3.62 | 165 / 171 |
| A 3 GHz | 3.85 | 4.49 | 2.94 | 3.61 | 164 / 171 |
| D 3.02 GHz | 7.88 | 7.45 | 6.99 | 6.57 | 247 / 255 |
| Sum or maximum | 16.64 | 16.39 | 13.58 | 13.79 | 247 / 255 |

With one repetition per case the aggregate wall difference of −1.5% and the backend difference of +1.5% do not establish a speed change. [Timings](timings.csv) · [Saved repeats](repeat.csv). All six timed pairs reproduced the screening fields and directed edges exactly. No single-edge or replay timing claim is made.

## Reproduce and inspect

Run `python quick.py` in this directory for the worst samples and two deliberate faults, or `python edge.py` for the specific single-edge failure. A 1 micrometer edge displacement was detected. Adding 1% of the HH difference peak to a copy of the saved A 3 GHz filled field raised the discrepancy at 180° above 7 dB, failing both references.

[Methods, source lines and rerun instructions](METHODS.md) · [Independent checks](references.csv) · [Change caused by each step](changes.csv) · [Coverage audit](audit.log)

[Individual looks](angles.csv) · [Frequency summaries](frequencies.csv) · [Depth cuts](summary.csv) · [Exterior checks](mesh.csv) · [Controls](controls.csv) · [Fault log](quick.log) · [Older benchmark](historical.csv)
