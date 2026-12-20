# Linux pilot and exact inputs

Work in isolated scratch directories. All source is from 14cole/20261028_GRIM. Use the exact Git blobs with automatic line ending conversion disabled. Inspect the source first. No remote payload is required at runtime. Preserve previous evidence. [Windows instructions](WINDOWS.md) use a separate three-revision campaign.

## Sources

The three revision and tools/GHOST tree identifiers are fixed in [campaign.py](src/campaign.py). Use separate exports of that directory for A, B and D. C used a clean tracked solver tree at its pinned revision. The extra files in that checkout were prior application results and were outside the module imports. Use a fresh C export for replay. Confirm the three exports by calling campaign.export on each pin, or use Git archive from the repository root and verify the tree IDs. Preserve the shipped native libraries for each revision.

D starts from C and applies these two patches in order from the root of its scratch tree. For an export of only tools/GHOST use git apply -p3 from the exported directory outside other repositories. There is no change to a shared checkout.

| Input | SHA-256 |
|---|---|
| [QR, correction and recovery](https://github.com/14cole/20261028_GRIM/blob/52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14/benchmarks/ghost-2d-interface-controls-9031e3af/01-qr-correction-recovery.patch) | adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c |
| [Adjacent-panel integration](https://github.com/14cole/20261028_GRIM/blob/b2aa194a1091dd73606156b814e49a0d79326680/touching.patch) | f019cf83c833e87898cd765b477c3271c9c76013ed88261e57b4fcd0e4727eee |

D also sets GHOST_HMATRIX_COMPACT_SAMPLING=1 using the path already present on C. No scheduler, alternate weighting, tighter fit or contact ordering changes. D is a bundle. These measurements cannot allocate its individual contributions. An independent cross-check should include separate ablations where the result warrants it.

## Pilot

Linux x86-64, Intel Xeon Platinum 8573C host, 4-core CPU quota and 16 GiB cgroup memory limit. Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1, psutil 7.2.2. One BLAS and assembly thread. Solver processes were consecutive. Other host activity and CPU frequency were uncontrolled. A preliminary PEC smoke trial was excluded from timing. The timing recipe uses a fresh interpreter per cell. Set A, B, C and D to the four prepared tools/GHOST folders, PY to the Python interpreter and OUT to a new local folder.

```bash
set -eu
mkdir "$OUT"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
for rep in 1 2 3; do
  case $rep in 1) order="A B C D";; 2) order="D C B A";; 3) order="B D A C";; esac
  for item in metal:2.15 magnet:1.56 pair:1.45 coat:1.55 grain:1.13 sheet:1.22 gap:1 dielectric:1.46 airfoil:1; do
    name=${item%:*}
    for arm in $order; do
      export GHOST_HMATRIX_COMPACT_SAMPLING=0
      if [ "$arm" = D ]; then export GHOST_HMATRIX_COMPACT_SAMPLING=1; fi
      "$PY" -IB src/worker.py "${!arm}" "$name" "${item#*:}" automatic 1 "$OUT/$name-$rep-$arm.json"
    done
  done
done
"$PY" -IB src/compare.py "$OUT" pilot "$OUT/summary"
```

Unset unrelated GHOST environment variables before starting. The same geometry input digest, frequency, degree and actual system size are required within each comparison. The stock airfoil uses inches, 20 panels per wavelength as specified in the file. It is unwarped. See [the generated loops](src/scenes.py), [mesh counts](src/worker.py) and [two fixed fixtures](fixtures/). The gap fixture uses the asymmetric bodies600 shape with 96 panels per primitive. All others use metres. The two-channel direct API requests 361 integer azimuths including both 0 and 360. Conditions are computed. Diagnostic return permits a quality failure to be recorded. All timing gate flags are retained. Field hashes use complex128 rows in azimuth, VV, HH order. No fit seed override.

Timing covers entry into execution scope through solver return. It excludes interpreter startup, input construction, exporting data and independent diagnostics. RSS is process high water. Never add overlapping substage times. The summary uses the median of per-round sums and the median of per-round maximum RSS. It describes this workload mix only. A, B and C each dispatched dense LU on every pilot case. Automatic angular compression remained enabled. A field match does not establish mesh convergence or a new physical tolerance.

## Separate compressed controls

After the timing rounds run src/check_compressed.py with interpreter options -IB, root, case and C or D, saving stdout as JSON. Use the same environment as above. Each diagnostic captures every simulated solution column, computes b−Ax with a newly assembled dense operator, evaluates physical and row-equilibrated errors via the dense factor and compares the far field against a direct dense solve. The diagnostic uses the same implementation of dense assembly as each arm. Verify the two dense digests agree. Audits ran in parallel, and their timings are excluded.

For the three compressed timing controls set MAIN to C, TEST to D, PY to the interpreter and OUT to a fresh directory. Run bash src/compressed.sh from the kit. Run src/ctables.py on OUT and a fresh summary directory. Three pairs per case with order CD, DC, CD. Inspect for digest or dispatch drift. The all-row diagnostic applies only to its own solve. Digests let reviewers check agreement with the timing runs. Native runtime, independent analytical convergence, reciprocity, energy, GPU, mixed precision, mesh certification and comparisons above 2,996 unknowns remain outside the pilot.

## Compact verification

Validate SHA256SUMS.txt and use python -IB src/check.py for the published tables, python -IB src/test_campaign.py for disposable checkpoint tests. The publication excludes raw solution vectors and private logs. A rerun is required to independently regenerate the field differences. Pilot timings do not use the desktop parent monitor. Its three-arm Linux launch and resume test is a separate functional check.
