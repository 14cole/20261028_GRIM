# Reproduction and boundaries

[Findings](README.md) · [Independent checks](REVIEW.md) · [Native Windows enrollment](WINDOWS.md)

The source pins are separate Git trees in the same repository. Use literal Git blobs with automatic line ending conversion disabled. Review branch files before use. Work only in a new local scratch area. The experiments do not require any changes to a shared checkout.

| Name | Source |
|---|---|
| BASE | [9031e3af, unmodified solver](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST) |
| N | [fe7e8ce8, model, monostatic fixtures and field scores](https://github.com/14cole/20261028_GRIM/tree/fe7e8ce8558a247f0a89e960c19ed14eec9f1263/src) |
| B | [b2aa194a, adjacent-panel patch and batch comparison](https://github.com/14cole/20261028_GRIM/tree/b2aa194a1091dd73606156b814e49a0d79326680) |
| A | [184b439f, dielectric shapes, estimator and dual routines](https://github.com/14cole/20261028_GRIM/tree/184b439fa98ba7217f4d0a470ec6d482080f5c1f) |
| TRIAL | [A setup](https://github.com/14cole/20261028_GRIM/blob/184b439fa98ba7217f4d0a470ec6d482080f5c1f/REPLAY.md#setup) using [01 and 06](https://github.com/14cole/20261028_GRIM/tree/52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14/benchmarks/ghost-2d-interface-controls-9031e3af), configure.py and localize.py |

## Offline

Run `python3 -B src/check.py` at this evidence root with NumPy. It checks the tree inventory, the hashes, the tables, matching field and solution digests, estimator streams and sampled statistics. It does not regenerate the matrices or perform a solve. Local input paths, executables, workspaces, temporary factorizations, right-hand sides and dense operators are omitted.

## New runs

Use a Linux x86-64 machine with native GHOST dependencies, a private temporary directory and sufficient RAM and disk. The original run used Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1, a four-CPU quota and 16 GiB. Clear inherited solver overrides. Keep dense diagnostics separate from wall-time work. Use a dedicated local scratch volume with several GiB free per study. Each script leaves any temporary data in the chosen private scratch directory. Do not run these scripts out of a product checkout.

Set P to the absolute Python path and REPO to a clone containing the pinned commits. POINT is the absolute path of this published evidence tree. Set TRIAL to the absolute path of the focused/tools/GHOST directory from the linked setup. Only flux and intervention studies need TRIAL. A, B and N point to standalone evidence roots.

```bash
set -eu
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1 GHOST_2D_MIRROR_LU=0
export P TRIAL
export L=$(mktemp -d)
mkdir -p "$L"/{scenes,assembly,material,base,work,tmp}
export N="$L/scenes" B="$L/assembly" A="$L/material" TMPDIR="$L/tmp"
export NULLS="$N"
git -C "$REPO" archive fe7e8ce8558a247f0a89e960c19ed14eec9f1263 src | tar -xf - -C "$N"
git -C "$REPO" archive b2aa194a1091dd73606156b814e49a0d79326680 src touching.patch | tar -xf - -C "$B"
git -C "$REPO" archive 184b439fa98ba7217f4d0a470ec6d482080f5c1f src | tar -xf - -C "$A"
git -C "$REPO" archive 9031e3af37857db4cd78c330b57722d0f03885a4 tools/GHOST | tar -xf - -C "$L/base"
cp -R "$L/base" "$L/fast"
(cd "$L/fast" && git -c core.autocrlf=false apply --whitespace=nowarn "$B/touching.patch")
export BASE="$L/base/tools/GHOST" FAST="$L/fast/tools/GHOST"
export G="$BASE"
cp -R "$POINT/src" "$L/work/"
cd "$L/work"
mkdir -p conditions stream bench mono time coat flux native correction
(cd "$FAST" && PYTHONPATH="$FAST" "$P" -B -m unittest discover -s tests)
bash src/width.sh
bash src/streams.sh
bash src/deliver.sh
bash src/coating.sh
bash src/large.sh audit metal pair magnet
bash src/large.sh time metal pair
for tag in metal pair; do
    PYTHONPATH="$BASE:$N/src:$B/src" "$P" src/inplace.py "$tag"
done
export G="$TRIAL" JOBS=1
for tag in petal_850_752 ellipse; do
    bash src/flux.sh "$tag"
    bash src/native.sh "$tag"
done
bash src/correct.sh petal_850_752 33 36 47
bash src/paired.sh ellipse 33
bash src/stress.sh
```

This sequence runs the studies separately for easier interpretation. The original cloud host also ran other numerical studies during timing. Large instrumented validation and speed measurements have separate processes. For the timing pairs, one benchmark process ran at a time on logical CPU 4, sharing the host quota. Wall time includes contention. CPU time is also sensitive to memory traffic. Use fresh local repetitions for performance decisions. No forecast is inferred from the memory usage of instrumented runs.

## Scope of numerical checks

- Strict termination was disabled in the diagnostic driver so that failed gate results are visible. Gate state is saved. No production limit changed. Solver acceptance on sampled rows never establishes an independent all-row result.
- For the monostatic assembly audit, the compressed solution and RHS of the candidate were saved temporarily. All columns were checked against the candidate dense matrix. Baseline and candidate dense solution, RHS and field digests matched. The uninstrumented times exclude the checks. Operator storage sums retained bytes across the two channels. Stage totals overlap.
- The coating residual uses the same mesh, materials and polynomial order. The saved vector is b minus H times y. Subtracting it from b minus A times y isolates the operator contribution. Physical errors use infinity norms. Equilibrated errors use the common dense row and column scales and the 1-norm. The scorecard uses a maximum over angles relative to the channel peak. A mesh difference is not an absolute error bound.
- The condition audit computes every scaled inverse column by blocked dense LU solve, then records the largest column sum times the scaled matrix norm. This is a numerical reference. The estimator is timed on the same LU in all six width permutations. Stream tests use an explicit scaled inverse and its adjoint, with the production LU path checked for stream zero and any width-8 or width-16 miss. The fixed production stream remains unchanged.
- The cached flux study feeds dense coefficients to the existing hierarchical fitter. It measures the signed defect z transpose times (H minus A) times x on the reference solution. The positive-sign dB and phase fields here are diagnostic only. The separate native study uses directly queried kernels, the actual HH solution y, direct angular solves and the pinned research overlays. It checks the field against the negative projected residual, including a small dense solve and contraction discrepancy. It also records all-row errors. The adjoint uses the ordinary transpose. The word native in this study refers to Linux CPU coefficient queries.
- For each far block, the rank caps use evenly spaced columns and up to three times the rank in pivot-selected rows, with a relative pseudoinverse cutoff of 0.001. The cached screen operates on inner flux rows across all sources. The native screen restricts both rows and sources to the inner minus group. Its k4 and k12 estimates keep y fixed. They use exact reference subblocks, count unique samples within each block and exclude indices and workspace from storage. They cannot certify an implemented correction.
- The intervention trial queries the real coefficient oracle on the selected strips. It applies one extra inverse action on the estimated self-block defect applied to y. The input field for this step comes from the same solve, with no use of the dense matrix or adjoints. The dense reference is opened only after solver return. Entries include duplicate row-column intersections. CPU time for forming and applying the correction is instrumented. The research hook runs outside the normal acceptance path, so its gate flag alone cannot validate the modified solution. Use the independent full checks.

## Additional checks and provenance

The larger disjoint case received a second four-pair run after the noisy first pass. Reproduce it before creating tables, from the work directory, with the same environment and no affinity override. The reference driver writes time and mono inside the new working directory.

```bash
mkdir repeat
(cd repeat && cp -R ../src . && bash src/large.sh time pair)
cp repeat/time/*.json repeat/
```

The first run was constrained to logical CPU 4. The second ran with normal affinity and fewer concurrent experiments. It is a separate sensitivity check. CPU and wall samples are paired by case and repetition number within each campaign. The in-process check calls both kernels twice per incoming batch, alternating the first implementation. It compares every output byte and returns baseline values. Its thread CPU counts exclude verification and summarize only the repeated adjacent-pair integration calls.

Timing evidence is machine-specific. The first intervention runs used one control then one repair at each seed. The paired stress set used the reverse order on seeds 32, 34 and 36. Their extra CPU cost includes sampled queries, construction, application and the additional inverse actions. It excludes residual validation. Whole-process times include contention. The reported storage increment covers the factors and their indices. Temporary application buffers, oracle caches and any change to admission are unmodeled. Forecast and approval for automatic use would need a separate study.

A setup run referenced a missing condition fixture. The final stream script reads this study's all-column reference. An early adjoint diagnostic used the opposite sign, failed the closure assertion and was discarded. The retained native runs check the negative residual sign, with maximum closure below 1e-12. Temporary process-launch coordination and stale scratch wrappers are omitted. All experiments here are CPU only.

After the repeat, run `"$P" src/tables.py` from work to create the eight CSV tables.
