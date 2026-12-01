# Retained Compressed storage on a mixed cubic mesh

The reference and runs use the same 1,509-panel, 7,167-unknown graded mesh, 5 GHz, 180 monostatic incidence angles over a full rotation, and both polarizations. The literal input is a conductor quadrilateral in a thin lossy magnetic coating with a detached lossy dielectric across a tapering 0.10–0.22 mm air gap, rotated 214 degrees and translated to (−3120, 4975) m. Claude created the geometry and archived its Dense fields in the PR 11 correctness review. This fixture was held out from the earlier storage experiment. This study exercises fresh GHOST processes. The stored Dense comparison is used only **after** solving.

Current source tree: `3087561cce9d973041e9145ed979a31b2dcb0fe1`. Claude reference: branch `claude/stoic-johnson-3i6k4f`, commit `80a4d9a`, `audits/claude-2026-12-01/pr11-review/results/gapped_pr11_B_5_8.npz`. The reference specifies the same submitted mesh, against which the magnitudes below measure changes caused by solver storage. Physical discretization accuracy is a separate question. The loaded production libraries on this Linux host had available near, far and table entry points. One BLAS and assembly thread.

| Measure | Shipping | Pressure ACA trial | Post-assembly SVD trial |
|---|---:|---:|---:|
| Retained H-matrices, both polarizations, MiB | 421.8 | 372.5 | 410.4 |
| Peak whole-process-tree RSS, MiB | 873.5 | 823.0 | 862.6 |
| Process CPU seconds | 86.7 | 118.0 | 106.2 |
| Maximum difference from stock, peak-normalized complex fields | 0 | 3.70e-11 | 2.93e-14 |
| Maximum difference from same-mesh Dense | 1.40e-10 | 1.41e-10 | 1.40e-10 |
| Production quality gate | pass | pass | pass |

One fresh job per configuration. The RSS sampler summed process-tree resident sets at 20 ms intervals. Baseline and candidate wall times were 134, 346 and 347 s respectively in this trial. They experienced different shared-container CPU loads and the two candidates ran concurrently on the same logical CPU for most of their duration. CPU seconds are a broad cost diagnostic. Further validation needs isolated, alternating complete jobs near a real memory limit. This experiment cannot establish speed rankings or practical maximum model size on a physical 32 GB desktop. Windows untested.

**Pressure ACA.** For lists predicted in advance to be dense, disable only that early decision so shipping adaptive cross approximation can measure the actual ranks and invoke its normal fallbacks. Keep shipping tolerances. This gave 5.8% lower observed peak on this P3 mixed case and previously gave 13.1% lower peak on the unrelated P1 mixed case, with negligible opportunity on an airfoil. At 5.8% observed peak improvement and higher CPU time, a possible follow-up is a forecast-driven, under-pressure branch, tested at actual constrained sizes. The 32 GB workstation benefit is unknown.

**Post-assembly SVD.** This distinct alternative keeps the exact planned integral queries but repacks each proactively dense material-weighted list only if it saves at least 10% of its own numeric bytes and every row meets relative raw and material-scaled absolute-sum limits against the actual dense block. It preserves exact-zero rows or keeps the whole block dense. Of 86 lists examined, 51 were repacked. Worst accepted row ratio in either norm was 7.11e-13. It saved 1.2% observed peak and added CPU work. Close this version as a general default.

**Literal zeros and shared-polarization values.** The additional stock assembly instrument counts 255.7 MiB of explicit near and dense-far complex values across both polarizations. It found 3,983,636 zero entries (60.8 MiB, or 58.8 MiB after one bit for each original coefficient). None occurred in an entirely zero 16×16 tile, including edge tiles. Entire zero columns account for only 5.1 MiB. Comparing corresponding TE/TM lists, 88.5 MiB of single-channel values were bitwise identical but only 5.2 MiB fell in entirely identical 16×16 bricks. Shared-value and zero ceilings overlap. These numbers are byte ceilings on representations and are not measured process savings. A region/component-aware layout or sparse expansion has to price tile access, forward/adjoint products, sample-row extraction and inverse construction, all of which currently consume contiguous arrays. A simple all-zero-block test has no benefit here.

## Reproduce

Run from this directory with an unmodified checkout or archive containing `tools/GHOST` from the source commit above. Python, NumPy and SciPy versions are in `results/host.json`. The command schedules trials sequentially in fresh processes; running on an otherwise idle machine should give more comparable wall times.

```sh
bash reproduce.sh /path/to/3087561-checkout /path/to/new-output-directory
```

`PLAN.md` records the threshold used. `results/summary.json` contains scored fields, actual process peaks and clocks. `inventory.json` counts coefficients, including all coefficients belonging to an empty 16×16 brick/whole zero row/column, rather than a count of bricks/rows/columns. `results/control.jsonl` contains a synthetic full-rank fallback, a low-rank matrix with an exactly zero row whose roundoff trips the guard, and an accepted synthetic low-rank matrix. All observed full complex fields, per-polarization storage costs and SVD decisions are present in `results`.
