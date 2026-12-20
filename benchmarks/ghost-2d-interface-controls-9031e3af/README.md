# G2D-0010 · Direct flux on closed nested interfaces

**Research only.** Keep the current product behavior. The high-contrast example clears the backward-error checks but crosses the field target on 43 HH angles. A further 4.17% increase in unknowns changes the cost dramatically. No automatic selection or new option is proposed.

[Comparison data](comparisons.csv) · [Checks, residual components and hashes](details.csv) · [Earlier controls](https://github.com/14cole/20261028_GRIM/blob/78997be3d0bfca882691f44eea9d07453239f19d/orchestration/evidence/records/cloud/G2D-0007-v001-investigation.md) · [Independent findings](https://github.com/14cole/20261028_GRIM/blob/dedf5f981e50290f8f5934081fcdfdd6820e5674/orchestration/evidence/records/claude/G2D-0007-v001-review.md)

## What was measured

20 December 2026, Linux x86-64, 4 shared cores, about 15 GiB RAM, Python 3.13, NumPy 2.4.6, SciPy 1.17.1. One assembly and BLAS thread per child. Fresh processes, other workloads on the same host. Use coefficient requests and retained bytes to assess efficiency. Wall time is descriptive. Validation adds matrix products and scratch traffic. The 2:1 comparison ran A C C A. Each high-contrast method ran once per mesh.

A uses the research correction, weighted sampling with squared row multiplier and original column multiplier, weak Maue flux. C adds direct flux eligibility for complete TYPE 5 cycles. The harness changes only the type test and enables the existing direct kernel. Connectivity, orientation, material continuity, separation and wavenumber checks remain. F is a historical control with direct flux and the original row multiplier. All three require overlays 01 and 06 in this kit. These are research comparisons against each other and a dense reference. They are not performance claims about released GHOST.

Each shape has an outer circle of radius 0.10 m in air, shell permittivity 3.4 − 0.08i, and a core centered at (0.012, 0.006) m, with relative permeability one throughout. Mid and hi use the affine transform in shell.py at core permittivity 400. Slim uses a 2:1 ellipse with semi-axes 0.045 and 0.0225 m, rotated by 0.41 radians, core permittivity 100. Each loop has 2,304, 2,400 or 1,536 sides respectively. All cases use 1 GHz, P1, azimuths 0 through 360 degrees inclusive and both polarizations. Fit seed 28, validation stream seed 923641. The 256 and 105 column batches use automatic RHS compression. The dense reference uses direct RHS and weak flux on the same mesh.

| Shape | Method | Max rank | Queries M | Retained MiB | Peak MiB | Worst field | Columns over 1e-10 |
|---|---|---:|---:|---:|---:|---:|---:|
| slim, 6,144 | A | 85 | 14.58 | 323.1 | 644–645 | 7.36e-12 | 0 |
| slim | C | 43 | 13.25 | 312.9 | 634 | 5.76e-12 | 0 |
| mid, 9,216 | A | 301 | 43.43 | 891.6 | 1,443 | 1.95e-11 | 0 |
| mid | C | 47 | 19.95 | 428.4 | 949 | 1.21e-10 | 43 HH |
| hi, 9,600 | A | — | — | — | — | no result | no result |
| hi | C | 298 | 100.55 | 688.6 | 1,528 | 3.43e-12 | 0 |

**Include the failed control.** At 2,400 sides A exceeded the sampled hierarchical release limit. The subsequent tile attempt rejected its retained correction on the backward-error check. There is no matched performance delta for this mesh. C finished, but its 100,552,831 coefficient queries exceeded the square of system size. The metric includes repeated evaluations. The mechanism of this jump requires tracing builds and block ranks before drawing a conclusion.

Queries count shared pairs once. Retained storage sums both operators. Peak is process RSS, including the audit wrapper. Max rank is operator rank. Physical and equilibrated backward errors use dense matrix products for every delivered column, checked against 1e-12. Field errors are normalized to the peak of each dense channel. The production quality gate is reported even if it would decline a research solve. The strict audit also requires the separate 1e-10 field check. The proposed dB and phase tolerances are reported for investigation only. No samples reached −80 dB. No new independent physical reference or convergence test is claimed on these ellipses.

The largest HH difference on mid C is at 345 degrees. HH equilibrated contributions peak at 1.46e-13 from the operator difference and 6.42e-15 from the retained-system residual. These are separate maxima, not an additive bound on field error. The dB and phase differences peak at 8.65e-9 dB and 4.52e-8 degrees. The condition estimate grows from about 803,345 to 950,856 on the finer mesh. Do not infer a general improvement from either point. The next independent check should repeat A and C with additional seeds, use a refined reference around the offending angles and attribute queries to individual construction attempts.

## Replay on Linux

Use a new, detached scratch worktree at [9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4) with its normal scientific Python environment. Review all scripts and patches first. KIT must point to this folder. Set TREE and OUT to unused locations. Use a local scratch volume with several GiB free. Large cases use multiple GiB of scratch for the temporary coefficient and residual blocks. Run one study at a time. Keep existing checkout and evidence directories intact.

```sh
git worktree add --detach "$TREE" 9031e3af37857db4cd78c330b57722d0f03885a4
git -C "$TREE" -c core.autocrlf=false apply --whitespace=nowarn "$KIT/01-qr-correction-recovery.patch"
git -C "$TREE" -c core.autocrlf=false apply --whitespace=nowarn "$KIT/06-weighted-interface-correction.patch"
python3 "$KIT/reproduce.py" "$TREE" smoke "$OUT/smoke"
python3 "$KIT/reproduce.py" "$TREE" slim "$OUT/slim"
python3 "$KIT/reproduce.py" "$TREE" mid "$OUT/mid"
python3 "$KIT/reproduce.py" "$TREE" hi "$OUT/hi"
```

Use case **refusal** to run hi A separately. A nonzero exit is expected if both methods reject. Retain the first and last reasons. Never count an exception as a numerical pass. The earlier cases **lo**, **ecc** and **ring** replay G2D-0007. Ring includes F and C seeds 28, 29 and 30. Only ring uses the concentric series, and the mesh is polygonal. The script creates a new directory per invocation. Keep assertions enabled. The CSV columns full_p and full_e give physical and equilibrated maxima. The ret_e and op_e columns split the retained and operator contributions using dense scaling. The partial timing columns are in seconds. Stored hashes identify arrays on the stated host, with no cross-platform bitwise requirement.
