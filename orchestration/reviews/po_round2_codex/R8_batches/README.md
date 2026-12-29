# PO SOLVER CROSS REVIEW 2 (Codex): R8

**Verdict.** The 1,001-frequency zero-ohm sweep matched three shorter calls exactly on both shapes and matched bare metal within numerical roundoff, even though PO still missed the 3 dB target on 28.54% of the sphere samples.

## Two distinct tests

Codex ran GRIM at `c7edff98` on a 25 mm radius sphere with 960 triangles and a 50 mm cube with 12 triangles. Each had 24 azimuths from 0° to 345° by 15°, elevation 0°, and 1,001 frequencies from 1 to 10 GHz in 0.009 GHz steps. Both meshes were binary STL. All runs used the existing PO path.

**Code regression.** The [production split](../../../../GRIM_Backend/po/calculation/mesh_estimate.py#L1112-L1126) is 500 + 500 + 1. A second run used separate calls of 499 + 499 + 3 with the same zero-ohm table. The two sets of stored VV, HH and VH complex values agreed exactly at every corresponding index. The third comparison was bare metal over the full band.

| Mesh | Complex entries | Unequal after regrouping | Largest absolute difference from bare | Entries above 10⁻¹² |
| --- | ---: | ---: | ---: | ---: |
| Sphere | 72,072 | 0 | 6.94 × 10⁻¹⁸ | 0 |
| Cube | 72,072 | 0 | 1.55 × 10⁻¹⁷ | 0 |

The comparison uses absolute differences in saved amplitude units, including near zeros. The bare and zero-ohm outputs have some different low bits. The comparison tests zero impedance only. It does not certify nonzero materials or general batch invariance.

**Independent physical check.** Codex used the [Mie series outside GRIM](../R4/score.py) for the ideal metal sphere. At ten entries around the start and batch boundaries, the largest difference between two numerical evaluations was 1.07 × 10⁻¹⁴ dB. This spot check does not bound geometry error. No independent physical reference was used for the cube.

| Reference depth from the sphere sweep peak | VV over 3 dB | HH over 3 dB |
| --- | ---: | ---: |
| 0 to less than 10 dB | 6,088/23,256 | 6,088/23,256 |
| 10 to less than 20 dB | 768/768 | 768/768 |
| All | 6,856/24,024 | 6,856/24,024 |

At 3.331 GHz, azimuth 30°, elevation 0°, both VV and HH gave −25.32093 dBsm against −32.51976 dBsm, a signed error of +7.19883 dB at 11.07887 dB below the reference peak. The same discrepancy occurs without the zero-ohm file. The code checks do not explain this physical error.

![Level and difference over frequency and azimuth](batch.png)

## Repeat

`python orchestration/reviews/po_round2_codex/R8_batches/check_batches.py`

[Full sweep by frequency](sweep.csv) · [Individual boundary samples](boundary.csv) · [All sphere levels and differences](all_looks.npz) · [Regression counts](results.json) · [Script](check_batches.py)

The NPZ arrays for levels and differences are indexed by azimuth, frequency and polarization in that order. Reference level and depth depend only on frequency. All test files are generated locally.
