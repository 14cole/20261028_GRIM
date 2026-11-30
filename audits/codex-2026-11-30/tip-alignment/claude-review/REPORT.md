# Independent check of Claude’s twin sweep

All 14 published polarization arrays reproduce the reported errors. The 48 attempts cover four frequencies, three input densities, and four route/threshold settings. A refusal has a saved decision and reason. The archive contains the finest reference per frequency and the published fields. The other two uniform reference fields and the rejected trial fields were not stored in that NPZ. Reference spreads and trial changes in this check therefore come from the original run records. No new solver run was used for this archive check.

| Route and gate | Correct | Wrong | Refused |
|---|---:|---:|---:|
| Shipping fine P1 | 0 | 0 | 12 |
| Publish fine P2 after P2 h-refinement | 2 | 1 | 9 |
| Publish P3 after P2/P3 on the same panels | 1 | 1 | 10 |
| Same P3 route, all six change limits ×0.8 | 1 | 1 | 10 |

The P3 fields from the two gate settings are bit-identical wherever both publish. At 4.4 GHz and 20 PPW, the unscaled TE field error is `1.2726736e-3` with `7.7730821e-4` measured change, both expressed as fractions of peak amplitude. At 4.5 GHz and the same density, they are `7.7676880e-4` and `4.7457609e-4`. The ratios are about 1.64 in both cases; only the first exceeds `t=1e-3`. All four settings declined the 4.2 and 4.3 GHz meshes.

There are two distinct threshold calculations. For the specific 4.4 GHz result, a maximum-complex-change limit below `0.7773082t` would decline it. In the previous controller’s six measured metrics the complex maximum reaches the largest fraction of its allowed limit, so this is also the switching point if all six vary together. A factor of 0.75 would already decline the recorded pair. The reciprocal `change/error ≈ 0.61077` instead gives the multiplier one would fit **assuming** this sample’s error/change ratio held at the accuracy boundary. Neither calculation establishes a generally reliable tolerance.

Claude’s independently generated field and the prior public controller’s published field agree to `6.87e-14` TE and `7.20e-15` TM of peak. At 4.4 GHz Claude’s uniform Galerkin reference differs by `8.20e-7` TE from the preceding independent Nyström reference and by `2.56e-7` TE from the preceding separately refined Galerkin reference. These checks use the original complex amplitudes at all 180 directions with no fitted phase, scaling or angular shift. The stop decision stands for both enriched routes.

The four files under `upstream/` were retrieved from `14cole/20261028_GRIM`, `claude/stoic-johnson-3i6k4f` at `2aace482116d7eebab0a6c8abaa34e41aeb01ee9`, directory `audits/claude-2026-11-30/controller-review`. Each retrieved Git blob was checked. The files in `prior/` come from the unpacked `gap/witness` evidence at `22f04f5e156e28b7d3c1d240e8ba820aa8acd47c`. `galerkin.npz`, `nystrom.npz`, `published.npz` are G26, N12a and original respectively, and `gates.json` is `gap/witness.json`.

```bash
sha256sum --quiet -c INPUT_SHA256SUMS
python score.py | cmp results.json -
```
