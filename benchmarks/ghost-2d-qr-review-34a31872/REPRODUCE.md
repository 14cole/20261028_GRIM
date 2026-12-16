# GHOST 2D independent QR and correction review

Use the original Git files and line endings from 14cole/20261028_GRIM at `9031e3af37857db4cd78c330b57722d0f03885a4`. The patch in this directory is standalone. Applying the older support patches as well will conflict. Only `01-qr-correction-recovery.patch` changes solver code. The selection and weighting probes live in the harness. No auxiliary checkout from an earlier handoff is needed.

## Check the archive

Extract the ZIP into a scratch directory on Linux. Use CPython with NumPy and SciPy. The original measurements used Python 3.13.5, NumPy 2.4.6 and SciPy 1.17.1 on x86-64 with one assembly worker and one BLAS thread per trial. Assertions must be enabled.

```sh
sha256sum -c SHA256SUMS
export P="$(command -v python3)"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
"$P" compare.py
"$P" timing.py
"$P" verify.py
```

These scripts verify the saved arrays and digests, recalculate field agreement, check full-column counts and reproduce the cylinder comparisons. To recompute the per-column residuals themselves, rerun the solves. Solution blocks are exchanged through anonymous temporary files and released after their dense audit.

## Check out the two arms and run tests

In a separate extraction, set REPO to a local checkout containing the pinned revision. Install the repository's dependencies and ensure the shipped native library loads. The evidence directory and both trees must be isolated from active projects.

```sh
rev=9031e3af37857db4cd78c330b57722d0f03885a4
git -C "$REPO" -c core.autocrlf=false worktree add --detach "$PWD/base" "$rev"
git -C "$REPO" -c core.autocrlf=false worktree add --detach "$PWD/review" "$rev"
git -C review -c core.autocrlf=false apply --check "$PWD/01-qr-correction-recovery.patch"
git -C review -c core.autocrlf=false apply "$PWD/01-qr-correction-recovery.patch"
(cd review/tools/GHOST && "$P" -m unittest discover -s tests -v)
"$P" support.py base
"$P" support.py review
"$P" recovery.py n5_100 .78
```

The .78 GiB injected replay is near an admission boundary. Run `"$P" recovery.py n5_100 plan` to see how it falls on a different host. One valid batch is followed by a synthetic correction rejection. The expected recovery uses newly admitted tiles. The tests separately exercise a dense retry, cancellation, refused optional allocations and double failure.

## Re-run the numerical study

Use a fresh raw directory. Move the archive's existing raw folder aside before a full regeneration. Keep sufficient scratch space for several dense solution blocks per audit. The runner relies on POSIX file descriptors. Native Windows runs need a file-based replacement for that process handoff or an independent harness. The primary numerical runs use 361 incidences, including 0 and 360 degrees. The diagnostic cases use 72 incidences from 0 to 355 degrees. Every case includes VV and HH.

```sh
mkdir -p raw
bash accuracy.sh
for j in 1 2 3; do bash anchors.sh "$j"; done
"$P" batch.py rect n5_100 L,W,U,R,S short=1 a=72
"$P" batch.py circ circle_400_768 L,W,U,R,S short=1 a=72
for group in one three four; do bash suite2.sh "$group"; done
bash probe.sh
"$P" compare.py
"$P" timing.py --run
```

Timings should be repeated in isolation. The original Linux batch could have independent processes running on other CPU cores. The raw file `seconds` field in an audit includes extra work to transfer solutions and evaluate diagnostics. Use the separate timing table to compare wall time. Each timing trial has no solution capture. The digest, mesh, coefficient requests and rank are checked against its audited arm.

## How to interpret the files

* `full100`, `full200` and `full400` are 1 GHz nested rectangular dielectric cores. `original` is the pinned weighted solver, `weighted` is the review patch under that same setting and `standard` is the unforced review default. `half` is the large coating at 0.5 GHz with batch size 128. `tiled` uses that geometry at 1 GHz, batch size 256, and forces the tiled backend. The large H-matrix threshold override used to exercise tiles has no change in the product patch.
* W is the existing weighted fit. S uses the ordinary unweighted default. U disables the paired-density strategy with its linked fit and truncation adjustments. L retains it only for lists touching multiple interfaces. R squares only the extra row multiplier, raising the maximum factor from 8 to 64. M raises it to power 1.5. Columns are unchanged in R and M. The methods are diagnostic substitutions in individual Python processes. The local L strategy uses an edited in-memory copy of the routine from the pinned solver.
* `run.py` clears inherited GHOST overrides, disables mirror LU and fixes the validation seed in this harness. It sets strict termination off in order to retain condition failures for diagnosis. Consult the recorded gate and condition values. The raw `method` field records the base fit. The `test_variant` and `options` fields disambiguate experimental changes.
* `trial.py` hashes the exact RHS and compares every recovered solution column with all dense equations on that mesh. Every reference uses double-precision dense LU with angular compression off. `gates.py` computes the supplemental magnitude, phase and complex criteria, separately from residual and condition decisions. `numerical_ok` combines the recorded gate, condition and both full-row backward errors. `old_field_ok` tracks the 1e-10 field comparison separately.
* `probe.py` observes the existing exact sample rows after a compressed solve and expands the sum of their scaled absolute residuals by the ratio of all to sampled rows. It uses the retained full denominator. This heuristic is not a bound. The instrumented field digest must match the corresponding audit.
* `support.py` uses a separate diagonal system with known solutions and a controlled change in row support. Its counts measure RHS columns processed by the factor, including basis columns and retries. They are not timings for a scattering problem.
* `compare.py` checks the two-interface cylindrical series by changing its truncation and solving a separate four-equation matching problem for each mode. The polygonal dense result is the algebraic reference. The smooth cylinder is the physical reference for these two fixtures only.
* `source-manifest.json` lists SHA-256 before and after each patch change. An absent source file has a null entry. The report and checker record this machine's observations. Last-bit differences, validation choices and counts can vary elsewhere.

## Extra robustness and timing checks

The complete first QR timing sequence shared a logical CPU with the diagnostic probe for part of the run. Those four records are retained under bench-qr. The reported comparison uses a fresh four-run repeat under paired-time-qr. Its process was pinned to a different core. Other comparisons used independent process order W, variant, variant, W. Their records appear in both timing tables.

Run the following after the numerical study for the two fixed-solution sampling tests and the clean QR timing sequence. The sampling test regenerates one solution, verifies its digest, and uses the dense residual vector to replay the built-in row choice for 128 seeds. The same seed is used separately for each polarization. This is a sensitivity test on a fixed solution. It does not simulate a rebuild or certify the selection rule. The 8e-13 and 5e-13 values are diagnostic triggers only.

```sh
"$P" resample.py circ-W
"$P" resample.py pair-S
"$P" retime.py
"$P" compare.py
"$P" timing.py
"$P" verify.py
```

An early sampling harness had a local Python name collision and stopped before writing results. The corrected script and its successful reruns are included. The patch was unchanged. For a new study run the timing trials sequentially on an otherwise idle machine. Use the clean repeat for the reported QR comparison and preserve the other run order as evidence of variation.
