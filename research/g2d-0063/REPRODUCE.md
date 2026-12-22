# Reproduction on Linux

Use a new scratch directory with ample disk and memory. Work from a trusted local clone with the four commits available. Inspect the scripts first. The commands below assume Bash, Git, GCC, Python with GHOST dependencies, and the repository in the current directory. No product installation, desktop process or remote job is required. The scripts are disposable research drivers. Use a fresh output tree for every new build.

```bash
R=$(pwd)
D=$(mktemp -d)
git -C "$R" archive 9031e3af37857db4cd78c330b57722d0f03885a4 tools/GHOST | tar -x -C "$D"
mkdir "$D"/{base,ref61,q,logs}
git -C "$R" archive 2285e103038fd2445e56b25652d153ebfe453f50:research/g2d-0061 | tar -x -C "$D/base"
git -C "$R" archive 5aa32d4d181a01993391be775c2f17a8edee072b:research/g2d-0061 | tar -x -C "$D/ref61"
git -C "$R" archive ghost-2d/accuracy-memory-0063:research/g2d-0063 | tar -x -C "$D/q"
cd "$D"
export P=$(command -v python3)
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 GHOST_2D_MIRROR_LU=0
(cd q && sha256sum --check EVIDENCE.sha256)
(cd base && sha256sum --check SOURCE.sha256)
sh base/native/build.sh
"$P" base/build.py tools/GHOST frozen
"$P" q/build.py frozen final
"$P" q/extra.py
"$P" base/suite.py final/candidate both
```

Use an otherwise clean environment without experiment overrides. The candidate, accuracy and memory folders are scratch implementations. They all carry the same assembly integrity and projection protections. Only the full candidate has both the row fit and memory edits. The fixed numerical inputs match the source manifest. The later 0061 commit supplies previously measured comparison rows.

## Numerical work

```bash
"$P" q/campaign.py audit
"$P" q/battery.py 3
"$P" q/threads.py
bash q/phys.sh
"$P" q/cylinder.py
bash q/diagnostics.sh
bash q/faults.sh
"$P" q/fallback.py
"$P" q/tiles.py build extreme stack insert shield
for k in extreme notch insert; do
  "$P" q/matvec.py final/candidate "$k" >>logs/trace
done
```

The audit runner captures all coefficients, verifies mesh, excitation and solution hashes, computes column scores against dense LU and discards its own temporary coefficient arrays only after a successful comparison. Retain the small JSON outputs. The first 28 stock and frozen scores are imported from the pinned G2D-0061 audit table after matching mesh hashes. The new column scores use a fresh dense solve. The six new variants have all three arms rerun. For a new baseline audit, use campaign.audit with variants stock, old, new and a new output folder. The matched timings in this study include fresh stock, frozen and candidate processes.

The original tolerance limits remain in force. A report can contain misses even when the solver's sampled checks passed. Scaled residuals refer to the original dense operator unless marked retained. The two terms in diagnosis.csv use the same solution, right-hand side and dense equilibration. Their maxima need not occur at the same angle. Degenerate or below-floor phase has no engineering interpretation.

## Timing and scale

```bash
bash q/clock.sh
"$P" q/scale.py
"$P" q/large.py
# The 5 GiB diagnostic refused the reference on this host.
"$P" q/large.py dense || echo "Inspect the refusal before trying the separate reference."
# Only after a memory refusal and at least 7 GiB of verified headroom
# "$P" q/reference.py
```

Adjust CPU affinity in clock.sh to an available set of four Linux CPUs. The timing lanes pinned one BLAS/assembly thread per process. Some checks and scaling ran on the same host. Each of the three techniques occupies each position once in the three-way timing order. High-contrast addenda alternate the two variants. Wall includes Python startup and exit. Solver time comes from the API call. Peak is Linux per-process high-water RSS in MiB. Neither a sum of worker peaks nor a Windows commit measurement is implied. The second large check requires Linux cgroup v2 and a numerical memory limit. If admission refuses a run, keep the refusal and do not force it. Run the reference alone. The timing arms use a 5 GiB solver budget at scale.

## Rebuild the tables

```bash
mkdir results
"$P" q/report.py results
"$P" q/observe.py results
```

Compare numerical results, hashes, backend and work counts first. Timing and allocator results vary. The files in changes/ contain line replacements with source and result SHA-256 checks for the scratch trees. The code diff is for review. It is relative to the frozen experiment, so it cannot be applied directly to main.

For the larger reference, the normal solver forecast required 5.64 GiB. The ordinary 5 GiB scale run refused before factorization. A new offline reference request used 6 GiB and four threads with the same unmodified production checks. The two compressed runs used 5 GiB and one thread. The preliminary projection guard and the additional tile study are separate experiments. The tiled recovery study is built by tiles.py after the main candidate and can be tested with `"$P" base/suite.py checked both`. No field is used as an alternative to a failed backward-error audit.

The 6 GiB two-polarization attempt also stopped. Available capacity entering the next channel was insufficient. The complete dense evidence used two fresh processes via `"$P" q/single.py` after both compressed arms finished. Use this approach directly after `"$P" q/large.py` to avoid repeating the known refusals. The script expects a cgroup v2 limit, a fresh large output directory from that compressed run and 7 GiB of free headroom before each reference. It uses the public TE and TM entry points, verifies the mesh and all four RHS and solution blocks, and joins VV then HH in the reported comparison. No dense accuracy or memory guard was disabled.

Run `bash q/combined.sh` after building the separate checked tree to repeat the routing tests with the recovery refinement included. Use `"$P" -I q/verify.py` for the published tables and checksum list. No approval to change production follows from a successful verification.
