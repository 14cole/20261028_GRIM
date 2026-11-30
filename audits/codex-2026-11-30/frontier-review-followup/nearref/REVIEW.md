# Corrected reference for the 5 GHz conductor–dielectric near pair

Use `near-pair-5GHz-graded-reference.npz` for this geometry. It contains the absolute complex TE and TM fields, each at 180 monostatic directions from 0° through 358°. Its SHA-256 is `07cd3a77ed7d5ed0a84f7f20ac4c814d9deeb8771857957d0d83114411e34a92`. Replacing the earlier 48-subdivisions-per-edge uniform P3 reference changes the order-19 component-map TE errors at 24 and 48 local panels per edge from 1.65e−5 and 1.17e−5 to **3.398e−5 and 1.281e−5**, respectively. Only the latter passes a 3e−5 worst-channel target. These are measured field discrepancies on one input.

## Independent reference construction

The archived `near.geo` has a five-edge PEC and a disjoint six-edge homogeneous material with εr = 3.2−0.14i and μr = 1.15−0.03i. The closest edges are 7.45 mm apart. The geometry is read literally. No fitting, reorientation of the physical fixture or adjustment of fields was used. The native meshes subdivide each of the 11 straight sides into equally spaced base panels and add geometrically clustered endpoints measured from both original vertices. The finest native mesh preserved all side lengths, original loops and material labels. The code checks this from the generated files.

The replacement uses main 394f782, specified-mesh Dense Galerkin with one thread and both channels, on 440 panels and a largest system of 2,040 unknowns. The finest base spacing was one fourteenth of each edge; the corner cluster ratio was 0.55, with 13 layers. Its native condition estimate was 32,866 and it passed the discrete quality gate. The 60 nm limit on generated corner spacing was inactive on the finest mesh (smallest element 108 nm). The P3 predecessor used a different ratio and layer count. A P2 control provides a separate basis check.

A second solver directly coupled the exterior traces on both physical bodies and the interior trace of the dielectric. It assembles the global Helmholtz single and double layers with Gauss–Legendre collocation. The exterior boundary equation uses the field and its outward normal derivative. The dielectric interior equation constrains their jumps and scales the exterior derivative by εr for TE or μr for TM. The PEC eliminates the normal derivative for TE or the field for TM. Angles and absolute phase are identical to GHOST. A single full solve per polarization includes every cross-body interaction. This uses a fresh mixed-body system and the prior vendor layer quadrature, and shares no Galerkin assembly, local scattering map, inter-body modal translation or coefficient truncation with the production reference.

| Comparison against replacement P3 | TE difference | TM difference |
|---|---:|---:|
| P3, 176 panels, ratio 0.5, six layers | 2.56e−6 | 8.80e−7 |
| P3, 275 panels, ratio 0.5, nine layers | 7.25e−8 | 2.47e−8 |
| P3, 374 panels, ratio 0.5, twelve layers | 8.96e−10 | 1.56e−10 |
| P2, 440 panels, ratio 0.55, thirteen layers | 1.62e−7 | 3.03e−8 |
| Global physical-trace Nyström, order 6/depth 6, close quadrature 32 | 5.14e−6 | 3.80e−6 |
| Global physical-trace Nyström, order 8/depth 10, close quadrature 40 | 6.71e−8 | 4.38e−8 |
| Global physical-trace Nyström, order 10/depth 13, close quadrature 48 | **6.97e−9** | **1.11e−10** |
| Claude's graded P3 reference, 8cb6a60 | **1.18e−8** | **3.13e−9** |
| Earlier uniform P3 reference, 48 subdivisions per edge | **2.45e−5** | **8.43e−6** |

The native 440-panel P3 reference took 4.68 seconds from geometry creation through numerical export and peaked at 340 MiB in a fresh process. The 4,420-unknown high-order trace comparison took 23.85 seconds and 1,212 MiB. These times omit interpreter startup and were measured on a shared Linux host. This study qualifies the reference to well below the scale of the diagnosed old-reference bias; agreement of discretizations is an uncertainty indicator and supplies no rigorous bound.

## Rescored component maps

| Local P1 panels per side at angular order 19 | TE error | TM error |
|---:|---:|---:|
| 6 | 5.56162e−4 | 1.19680e−4 |
| 12 | 1.80446e−4 | 3.91969e−5 |
| 24 | 3.39828e−5 | 7.25577e−6 |
| 48 | 1.28093e−5 | 2.87879e−6 |

All four archived map runs reproduced bit-for-bit when executed afresh with the original direct-moment script. Increasing the angular cutoff from 12 to 48 at six panels per edge changes the peak TE discrepancy from 5.56501e−4 to 5.56169e−4. The actual per-angle fields change by up to 1.66e−6 TE over those two settings. At 24 panels per edge, order 19→32 changes the fields by 1.13e−8 TE, while raising projection quadrature 32→48 at the same order changes the fields by less than 7e−16 in either channel. The dominant remaining error here is in the local spatial discretization. This corrects the previous low-error ranking and independently supports Claude's diagnosis.

## Reproduction and provenance

Run from this directory on Linux in a project numerical environment. `GRIM_ROOT` points to `394f7826bd80e69c71cd0d749424bcf45331c0be`. `EARLIER_MULTIPOLE` points to the `multipole` directory extracted from the bbbccc0 frontier study. `archived-fields/` contains original candidate arrays from that frontier study, Claude's original score JSON and refined 5 GHz field from 8cb6a60. The complete source and input of the new physical trace solver are included. `quadrature_vendor.py` is the untouched `audits/claude-2026-11-29/discretization-study/vendor/codex_coated.py` at Git blob `61bf3565f1fb7640d686899462b1a8bffc11b3bf`. Native sources and requirements are available at the stated main commit.

```sh
export GRIM_ROOT=/path/to/main
export EARLIER_MULTIPOLE=/path/to/previous-evidence/multipole
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
sh run.sh
python trace.py 6 6 32
python trace.py 8 10 40
python trace.py 10 13 48
python replay_maps.py "$GRIM_ROOT" "$EARLIER_MULTIPOLE"
cp results/p3-n14-d13-r0.55-f6e-08/fields.npz near-pair-5GHz-graded-reference.npz
python score.py
```

The new reference is for this literal pair, this frequency, and these incidence directions. The replacement and raw fields add no application option or runtime dependency. Windows and physical 32 GB desktop measurements were not made.
