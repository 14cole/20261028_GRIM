# Reproducing the GHOST 2D Phase 4 cloud study

The supplied scripts operate in an isolated directory on Linux x86-64. They use Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1 and the repository's native libraries. The runs used a four-CPU allocation with 16 GiB of RAM. Allow several GiB of local scratch for the anonymous solution streams. Use a single foreground process for timing. Python assertions must be enabled.

## Offline verification

From a fresh extraction of the kit run the following commands.

```sh
export P="$(command -v python3)"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
sha256sum -c SHA256SUMS
"$P" verify.py
```

The verifier checks every saved field digest, both halves of split LU, the fixed Windows fixture fingerprints, all test/reference input matches, timing controls, per-column counts, complex errors, engineering measures, the two cylinder series and the decomposition of field error. It regenerates the CSV tables. Use a fresh extraction to repeat the checksum step after regeneration, as decimal formatting and special-function libraries can differ. The per-column residuals are stored as double precision values in JSON. Recomputing residuals from scratch requires the solver and a rerun. No full system matrices or solution blocks are bundled.

## Prepare detached test trees

Use an empty disposable folder with the kit files, separate from the original evidence. Set REPO to an existing local checkout of 14cole/20261028_GRIM containing the pinned commit. Keep source line endings intact. The QR patch supersedes the earlier support-only patch. It is the common control in this study. Apply each rank experiment separately on top of it.

```sh
rev=9031e3af37857db4cd78c330b57722d0f03885a4
for tree in review seed-src pilot-src; do
  git -C "$REPO" -c core.autocrlf=false worktree add --detach "$PWD/$tree" "$rev"
  git -C "$tree" -c core.autocrlf=false apply --check "$PWD/01-qr-correction-recovery.patch"
  git -C "$tree" -c core.autocrlf=false apply "$PWD/01-qr-correction-recovery.patch"
done
git -C seed-src -c core.autocrlf=false apply --check "$PWD/02-rank-pilot.patch"
git -C seed-src -c core.autocrlf=false apply "$PWD/02-rank-pilot.patch"
git -C pilot-src -c core.autocrlf=false apply "$PWD/alt-svd-pilot.patch"
(cd seed-src/tools/GHOST && "$P" -m unittest discover -s tests)
(cd seed-src/tools/GHOST && GHOST_HMATRIX_PROJECTION_CHECK=1 GHOST_2D_DIRECT_FLUX=1 "$P" -m unittest discover -s tests)
```

The alternative in pilot-src is provided for reproducing the diagnostic comparison only. The weighting changes live entirely in experiments.py, invoked inside isolated processes. The candidate patch introduces no user setting.

## Solve again

Use the exports above. In a fresh working copy, preserve the supplied raw folder as a separate reference before invoking the scripts.

```sh
mv raw archived-raw
mkdir raw
bash rerun.sh
```

To run individual tests, use a separate scratch directory prepared as above. These examples run the high-contrast P3 case and the asymmetric nested control, then compare the rank strategies on the 6 GHz airfoil.

```sh
"$P" audits.py n120 wincoatHigh 3 WRDB
"$P" audits.py n5sk n5_100 1 WRDB skew=1 short=1 a=72
"$P" splitrun.py air6 final6- 4 trial:P trial:W trial:X time2:X time2:W
"$P" compare.py
```

Each child uses a clean process. Standard geometry units are metres. The airfoil uses inches, an exploratory global mesh of 20 panels per wavelength, and no added grading. The full monostatic sweep has 361 integer angles, including 0 and 360, and both polarizations. Diagnostic grids use equally spaced angles excluding 360. The field decomposition uses the 15 explicitly listed directions in run.py. Angle batch width is 256. Compression uses automatic RHS handling. Dense references use full RHS and double-precision LU. Both paths disable mirror LU. A fixed validation stream controls comparisons within this harness.

The default strict stop is disabled in the research harness to retain diagnostic output. The reported gate, conditioning and error tests remain visible. All numerical checks are recomputed against original dense rows. Each compressed batch is matched to the exact RHS byte digest before evaluating it. The large airfoil uses a separate dense process for each polarization, which preserves the memory admission checks. The two processes must consume the full stream in the order TE then TM. The smaller airfoil checks this workflow too.

## Reading the files

- comparisons.csv contains one row per compressed arm audited with dense LU. num_miss counts columns failing either residual bound. field_miss counts field violations. any_miss counts their union. strict_ok additionally checks the condition and reported gates. output_ok measures the separate engineering criteria.
- summary.csv and mesh.csv use the matched fitting studies. The 13 meshes are refinements of one body, not 13 independent geometries.
- changes.csv matches each reference, polarization and angle. It counts newly failing, cleared and persistent misses separately.
- rank.csv isolates rank changes with identical fitting parameters. Dense lists are summed over the polarization pair. The shared geometry coefficient counter is charged once. Historical raw requests is summed over targets and double counts shared queries.
- attribution.csv reports peak contributions normalized by the corresponding dense field peak. Different terms may peak at different angles and add with complex phase. The unresolved term includes floating-point error in forming differences and solving the residual equations.
- timing.csv contains solver wall seconds, CPU seconds, assembly time and process peak RSS in MiB. The four-thread airfoil trials run X then W, then W then X. The other comparisons are one-thread reversals. The first four-thread capture runs and the two-thread exploratory runs are separate from the timing table. The isolated runs check the field digest and work counters against the audited cases.
- stress.csv shows a controlled rank sweep on a 266 by 1,332 list. The work fraction counts requested coefficients plus the exact refetch if the factors are too large to store. Use "$P" stress.py with the seed-src tree for this component test.
- null.csv contains the separate bistatic experiment with 498 directions per channel. Run "$P" nullstudy.py --run to repeat. Its raw files have the prefix dark768 and are excluded from monostatic totals.
- windows-pairs.csv is the earlier Windows comparison at the support-only patch. best_any and best_residuals select the lower failure count of two complete runs independently. They do not mix angles. The Windows inputs were published at 8124e8c999a16dcb70fcfab50e171e84a5d6abce. The common Linux QR and recovery patch comes from 97ecbdcd7ed5645ebf5cfc1ac2c1e7b9e7678c12.

For an independent Windows run, replace the POSIX anonymous descriptors and Linux RSS counters with file-backed streams and Windows process monitoring. Compare matched profiles on the same host. Preserve all memory guards. Report denials separately.
