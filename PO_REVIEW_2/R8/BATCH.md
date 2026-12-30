# R8 · Zero ohms and the 500-frequency boundary

**The zero-ohm result agreed with bare metal, but a zero elsewhere in a coated sweep changed the response at nonzero impedance.** This violation of frequency independence was small in this test. No sample moved by more than 3 dB.

Run `python PO_REVIEW_2/R8/batch.py && python PO_REVIEW_2/R8/batch_score.py` from the repository root. Codex built this repeatability check outside GRIM. It uses the public mesh solver and the saved responses at c7edff98. The physical level change from partitioning a frequency list is exactly zero. The absolute physical uncertainty of each PO result is unknown.

A 190 × 140 × 60 mm PEC box in the positive octant, 12 triangles, meters, one bounce. The study used VV and HH, elevations 0° and 15°, azimuths 0°, 0.001°, 0.01°, 0.02°, 0.05°, 0.1°, 1°, 20°, 40°, 60°, 89.99°, 90°. There were 501 frequencies from 1 to 10 GHz by 0.018 GHz. The fixed CSV has 100 + 80i ohms throughout. The mixed CSV changes only the first sample to exactly zero. A third file has zero throughout. The 501-at-once diagnostic changes only the in-memory batch size from 500 to 501, keeping all inputs identical.

| Test against control | Samples | Changes >3 dB | Largest absolute change |
|---|---:|---:|---:|
| Zero CSV versus bare | 24,048 | 0 | 2.85 × 10⁻¹⁴ dB or less |
| Mixed versus bare at 1 GHz | 48 | 0 | 3.56 × 10⁻¹⁵ dB or less |
| Mixed versus fixed, identical values at 1.018–10 GHz | 24,000 | 0 | 0.009591 dB |
| Mixed in two batches versus one | 24,048 | 0 | 0.000892 dB |
| Fixed in two batches versus one | 24,048 | 0 | 0 dB |

At 1.018 GHz, 20°/0° VV, the fixed run gave −26.596688 dBsm, 4.164 below peak. The mixed run gave −26.606279 (−0.009591). At 10 GHz, 0°/0° VV, the mixed CSV gave −4.611513 dBsm in one batch, 2.635 below peak, and −4.612405 in two (−0.000892). Depth is relative to the comparison cut at fixed elevation, frequency and polarization.

The [coated-edge table](../../GRIM_Backend/po/calculation/coated_skin.py#L185-L210) adjusts grazing samples when **any** frequency on that face has zero impedance. That changes the common angle grid used by nonzero frequencies in the same batch. With the mixed CSV and standard batching the last frequency is alone and agrees exactly with the fixed CSV there. Increasing the batch limit by one moves it onto the shared grid. This is a numerical consistency issue distinct from bounce splitting or the joint search. Grouping the tables by metal status is an untested idea. No timing or accuracy gain is claimed.

[Complex fields](batch.npz) · [Maxima and levels](batch_summary.csv) · [Misses by depth](batch_depth.csv). The array axes are azimuth, elevation, frequency and polarization. The keys `whole` and `single` mean mixed and fixed respectively at limit 501.

![Levels and changes over azimuth](batch.png)
