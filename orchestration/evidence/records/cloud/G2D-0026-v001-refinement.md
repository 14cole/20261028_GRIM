# G2D-0026 · One earlier correction still misses a matrix error

Cloud research · 21 December 2026 · [Trial records](G2D-0026-v001-refinement.csv) · [Prior experiment](https://github.com/14cole/20261028_GRIM/tree/28d992dca921b9c410da1d1e752b0ca97413f6f5)

**Hold automatic selection.** Earlier correction removed 301 of 333 field misses in the same nine configurations. All 32 remaining misses were on one configuration. Tighter matrix fitting fixed that case in a separate control. The retained residual alone cannot certify the accuracy of the operator. There is no measured speed advantage from the numerical change.

## Design and reproduction

Linux x86-64, Xeon Platinum 8573C, four CPU quota, 16 GiB cgroup, Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1. Each solver ran in a fresh process with one thread. Use [main](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) with the pinned prior experiment's correction.patch (SHA-256 adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c). This is a comparison inside a research overlay. Main and the earlier review artifact are unchanged.

Use the prior experiment's src/sample.py and src/grid.py with each CSV tuple of panels, core, kind, GHz, seed, degree, threads and RHS. The dense reference uses direct RHS on the identical mesh. Each compressed arm uses automatic RHS with batches of 256 and 105, 361 angles each for VV and HH. Seed 0 preserves the kit's default. The dense reference is for measurement only. The following letters describe research arms in a temporary copy of src/contrast.py.

* **I** uses the prior weighted research fit on buried interfaces and the correction overlay as supplied.
* **S** uses exactly I's fit. Copy arm F's single correction logic, changing its trigger for non-sheet retained equilibrated error from 1e−13 to 1e−14. Keep the physical and equilibrated postchecks at 1e−12.
* **M** uses S's correction with the prior Z fit, which sets the matrix fit tolerance to 1e−13. This is an unconditional diagnostic control on three designated problems. It was never selected using the computed fields.

Nine dense references, 21 compressed audits, eight additional uninstrumented solves. Up to three audit processes overlapped. Use only the serial timings below for cost. The driver requests quality metadata even on failure. All compressed solves used the hierarchical backend, passed the reported gates and had estimated condition below 1e6. The 1.90 GHz case was close at 995,508. The external comparisons below are separate from the solver's own gate.

## Field error and cause

Each number counts complex amplitudes above 1e−10 times that channel's dense peak. Each row represents 722 columns per arm. All threshold misses were VV. An empty cell denotes an untested combination.

| Geometry | I | S | M | Maximum normalized error I → S |
|---|---:|---:|---:|---:|
| Asymmetric grain 1.90 GHz, default seed | 150 | 0 | 0 | 3.27e−10 → 1.11e−11 |
| Same, seed 7 | 151 | 0 | 0 | 3.33e−10 → 8.85e−12 |
| Grain, relative permittivity 900, 1.13 GHz | 32 | 32 | 0 | 1.65e−10 → 1.65e−10 |
| Grain controls 1.88 and 1.92 GHz | 0 | 0 | | identical in both |
| Magnetic dual | 0 | 0 | | 1.32e−11 → 1.22e−12 |
| Offset oval and lossy core | 0 | 0 | | identical in both |
| Petal, P2 | 0 | 0 | | 7.83e−11 → 7.92e−12 |

For the default seed at 1.90 GHz the equilibrated contribution from the retained solve fell from 1.07e−13 to 7.63e−16. The matrix error contribution stayed at 1.10e−14. At permittivity 900 the VV solve was already corrected. S added 43 HH directions and left the 1.11e−13 matrix term in place. M reduced the matrix term to 4.71e−15, with peak VV and HH field errors of 8.81e−12 and 1.88e−11. Maximum operator rank rose from 56 to 81 and requests from 2,431,692 to 2,500,136. These terms are maxima of separately normalized residuals b−Hx and (H−A)x. Their maxima need not occur together.

On all 15,162 audited compressed columns the largest physical backward error was 4.46e−15 or less and equilibrated error was at most 4.66e−13. S alone had 32 misses in 6,498 fields versus 333 for I. Its largest magnitude and phase discrepancies were 3.22e−9 dB and 2.09e−8 degrees. No reference field fell below −80 dB. The field comparison and both backward-error limits are unchanged. These results measure agreement on a fixed mesh. They do not establish continuum accuracy, reciprocity, energy conservation or performance at deep nulls.

## Cost and limitations

Two opposite-order pairs per case, in seconds. All eight timed field digests equal their own audit digests. Stage figures are medians. Assembly is hierarchical assembly. The solve column excludes angular compression overhead.

| Problem / arm | Wall range | Median wall | Peak RSS range MiB | Assembly | Factor | Linear solve |
|---|---:|---:|---:|---:|---:|---:|
| 1.90 I | 5.14–5.48 | 5.31 | 204.7–205.1 | 3.49 | 0.54 | 0.66 |
| 1.90 S | 5.04–5.34 | 5.19 | 202.5–205.0 | 3.28 | 0.56 | 0.75 |
| 900 I | 4.45–4.61 | 4.53 | 182.9–183.4 | 2.81 | 0.44 | 0.68 |
| 900 M | 4.59–4.65 | 4.62 | 184.7–184.7 | 2.91 | 0.44 | 0.69 |

I and S had identical coefficient counts, retained bytes and maximum operator and inverse ranks for each of the nine comparisons. RSS includes the process and the loaded libraries. Audited RSS also includes observation buffers. Counts of correction directions refer to internal solve columns, not all 722 delivered angles.

One Linux host, small systems, two timing pairs and a diagnostic trigger selected with knowledge of the earlier failure family. No Windows or large-scale extrapolation. The next test should seek independent operator error evidence on held-out material and frequency combinations before paying the cost of rebuilding. Keep the trigger and stronger fit out of production.

CSV SHA-256 f7abf600ba74fcb65cdd756ee5c3e26b7ea94d4a3ffc03c9640297fbb3642587
