# Reproduction and scope

The offline verification requires only standard Python 3.10+ and the files in this folder. Use a new private copy of this kit, with Linux line endings. Review sources first. All experiments are manual. Use one process at a time on an idle machine for timings.

```sh
sha256sum --check --strict --quiet SHA256SUMS
python3 -I -B verify.py
```

This checks the original tables, counts and field digest identities. A full recomputation requires a separate writable copy. It will replace tables in the **private** copy. Avoid rerunning over partially completed jobs. The raw solution, matrix and field arrays are regenerated locally. They are deliberately absent from the published evidence.

## Numerical runs

Use the existing Linux GHOST environment with the shipped native libraries, x86-64, CPython 3.13.5, NumPy 2.4.6 and SciPy 1.17.1. Reserve at least 6 GiB of scratch space plus the source export. The dense reference uses a 13 GiB solver allowance. A larger host is fine if the same planning decisions and checks are retained. Set REPO to an existing local repository containing the exact base below. Use a clean shell with no other GHOST overrides. Do not use optimized Python that removes assertions.

```sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1
mkdir main local
git -C "$REPO" archive 9031e3af37857db4cd78c330b57722d0f03885a4 tools/GHOST | tar -x -C main
for r in 0 1 2; do
    suffix=$r
    if [ "$r" = 0 ]; then suffix=""; fi
    for m in s w tail; do python3 -B probe.py "$m$suffix" "$m" "$r" 1; done
    python3 -B ablate.py scale "$r"
done
python3 -B probe.py sd sd 0 1
python3 -B ablate.py pair 0
python3 -B probe.py ref ref 0 4
python3 -B ablate.py ref2 0
python3 -B report.py solution
for n in 750 1500; do python3 -B clean.py "mesh$n" ref 0 "$n"; done
for r in 0 1; do python3 -B physical.py "$r"; done
python3 -B report.py physics
```

Seed indices 0, 1, 2 use fit seeds 20261017 through 20261019 and held-out draws starting at 7300100, 7300200 and 7300300. One draw was used per compressed run. Degree 1, fixed geometry, 3 GHz. TE maps to VV and TM to HH. Probe hooks capture actual reconstructed x and Hx. The dense process checks identical geometry, excitation, shapes and solutions, contracts Ay in every batch and uses the dense residual scaling. The two reference passes share the seed-zero standard arm as a control. The reference hashes in report.py are strict for the recorded Linux environment. On a different BLAS or host, investigate any difference with fresh dense references before interpreting it.

The response ablations operate only within each process. Standard uses final SVD fraction 0.5 on this case. Tail uses 0.05. Scale starts from the existing weighted mode and disables paired-density sampling and the associated half target, retaining 0.05 and the fit multipliers. Pair keeps the paired-density selection, half target and 0.05 but suppresses the extra row and column multipliers. The existing weighted arm includes all three. Weighted parent metadata is common to both ablations. The underlying acceptance limits stay fixed.

## Timings without diagnostic matrix products

```sh
for item in 0s 0w 1w 1s 2s 2w; do
    rep=${item%?}
    mode=${item#?}
    python3 -B clean.py "time$mode$rep" "$mode" "$rep" 3000
done
python3 -B report.py timed
for tag in solo0s quiet0w quiet1w quiet1s; do
    case "$tag" in *s) mode=s ;; *w) mode=w ;; esac
    taskset -c 0 python3 -B clean.py "$tag" "$mode" 0 3000
done
```

The timing script accepts the last character as the mode. Select an available logical CPU for taskset. The first three pairs originally ran on CPUs 0, 1 and 4, respectively, with other studies running. Use them for work counts and reproducibility. The second four observations used CPU 0 sequentially. One earlier weighted invocation was interrupted before measurement. Solver seconds refer to the call including setup inside the solver, elapsed starts before numerical imports, and RSS is the Linux process high-water mark. Geometry coefficients come from the common pair traversal and must be counted once. Operator storage is the sum across channels.

## 8 GHz operator diagnosis

```sh
python3 -B layout.py
for variant in stock tail tenth observe strata; do
    case "$variant" in
        observe|strata) STRATA="$variant" python3 -B wing3.py "$variant" 2 ;;
        *) python3 -B wing3.py "$variant" 2 ;;
    esac
done
python3 -B report.py wing=stock,tail,tenth,observe,strata
python3 -B scan.py
python3 -B extra.py single
```

The observer validates the pinned airfoil snapshot and captures the pre-SVD factors that match the actual stored block. The observer exits at validation. Its sentinel never substitutes an answer. Both main validation calls run at their original limits. The extra native oracle checks span all 22,794 columns for each of the 356 rows per polarization and verify integrity before and after. The first stock and 0.05 runs used an earlier version of wing3.py that did not record tolerance or fraction in the visit metadata. The unchanged observation arm records both and reproduces their list decomposition exactly.

The in-memory sampler instrumentation in balance.py requires the exact original source bytes (including line endings) and checks its source anchor. It traces only lists without an existing paired initial sample. In the diagnostic full builds the two-channel assemblies used two threads, CPUs 0–1 or 2–3 in pairs. The response to a 0.005 fraction is a fresh build. The frozen results in each wing JSON reuse the identical original factors at four cutoffs. The separately censored 1e-13 fit arm has no result. Its observer began around 200 s and stopped the process at 400 s. The optional equivalent time-bounded probe on an otherwise idle and adequately sized machine is `timeout 400s python3 -B wing3.py fit 2`. Do not include that probe as a completed measurement.

The sensitivity sweep is an offline contraction on the captured 356 × 1,069 coefficient arrays. Scaling the captured entries can round differently from the live oracle. Test each guess independently using both channels and require all rows of this list to pass. The gap-triggered policy remaps a partner when the largest unsampled interval within a density exceeds twice the average global stride. Jitter picks one position per equal bin. extra.py also checks sizes, partner counts, ordering and fallback layouts on synthetic examples. No mesh files, private paths, generated solutions or native binaries are required in this kit.
