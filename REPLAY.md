# Reproduction and scope

[Findings](README.md) · [Mathematical notes](METHODS.md) · [Review questions](REVIEW.md)

## Pins and platform

- Main [9031e3af37857db4cd78c330b57722d0f03885a4](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4). CPU, native Linux libraries from that tree, binary64 complex values, mirror LU off. This source supplied the standard and weighted compression arms.
- Only the separate 688-panel correction comparison uses [01-qr-correction-recovery.patch](https://github.com/14cole/20261028_GRIM/blob/52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14/benchmarks/ghost-2d-interface-controls-9031e3af/01-qr-correction-recovery.patch). SHA-256 adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c. Direct RHS throughout that comparison. No other overlay is needed.
- Linux x86-64, four CPU budget, 16 GiB memory, Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1. The two figures used a separate plotting runtime with Matplotlib. No Windows, macOS, GPU or physical desktop run. Tests use one thread unless specified. Validation row randomness is replayed with a fixed harness stream. Generalization across other seeds remains open.
- Script [model.py](src/model.py) clears inherited GHOST variables in each study process, sets the fit and mirror choice and requests metadata even if a quality check were to fail. It uses the real solver and compact output. Stock limits, RAM checks and release diagnostics remain in place. Original angle arrays and full output digests are retained. Temporary RHS and density files are recreated locally during audit and excluded from publication.

## Verify the publication

In this evidence tree use Python with NumPy and SciPy. This command reads the data and recomputes the tables without importing the solver.

```sh
python3 -B src/verify.py
```

The checksum inventory pins all supplied files except itself. This validates file contents and recomputes summary rows, field digests, analytical series comparisons, timing matches and scaling overhead. All-row backward errors, peak memory and elapsed time require fresh solves for independent reproduction.

## New solves in independent scratch

Inspect the pinned code first. Set EVIDENCE to this folder, REPO to a clone containing both pinned commits and P to an absolute Python executable with the solver's existing dependencies. Use Bash and sufficient temporary space. Do not run the write-once scripts over published outputs.

```sh
set -eu
export P EVIDENCE REPO
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export GHOST_2D_MIRROR_LU=0
LAB=$(mktemp -d)
mkdir -p "$LAB/base" "$LAB/candidate" "$LAB/study" "$LAB/batches"
git -C "$REPO" archive 9031e3af37857db4cd78c330b57722d0f03885a4 tools/GHOST | tar -xf - -C "$LAB/base"
cp -R "$LAB/base/tools" "$LAB/candidate/"
git -C "$REPO" show 52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14:benchmarks/ghost-2d-interface-controls-9031e3af/01-qr-correction-recovery.patch > "$LAB/control.patch"
echo "adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c  $LAB/control.patch" | sha256sum -c -
git -C "$LAB/candidate" -c core.autocrlf=false apply --whitespace=nowarn "$LAB/control.patch"
export G="$LAB/base/tools/GHOST" GC="$LAB/candidate/tools/GHOST" R="$LAB/batches"
cp -R "$EVIDENCE/src" "$LAB/study/"
cd "$LAB/study"
export PYTHONPATH="$G:$PWD/src"
mkdir -p raw timing mono extra correction/extra guarded cost
cases='metal magnet pair shell grain coat curved2 curved3 circleV circleH'
for name in $cases;do "$P" src/locate.py "$name";done
for name in $cases;do bash src/suite.sh "$name";done
"$P" src/score.py
"$P" src/sector.py
bash src/mono.sh metal
bash src/mono.sh magnet
bash src/extra.sh
cp extra/688-points.json correction/extra/
(cd correction && G="$GC" PYTHONPATH="$GC" bash ../src/followup.sh grain 688)
```

The first discovery uses a 3° dense survey to locate discrete zeros. To freeze the published directions across hosts, copy raw/*-points.json in place of running locate.py, mono/*-points.json before mono.sh and extra/*-points.json before extra.sh. Small changes in coordinates can shift a null. If a fresh run differs, retain that evidence. The command below times the selected prototype independently of the shared diagnostic runs. Keep other work off the timing host. The balanced four-pair order is direct first, candidate first, direct first, candidate first.

```sh
bash src/paired.sh typical metal dense poly parallel nested
bash src/checkguard.sh parallel dense
bash src/fix_time.sh
"$P" src/tables.py
"$P" -c "from score import write;from verify import guarded;write('guarded',list(guarded(('parallel','dense'))))"
(cd correction && "$P" -c "import tables;tables.write('fits',list(tables.tighter()))")
"$P" -c 'import verify; verify.validate()'
"$P" src/test_spectrum.py -v
"$P" src/test_guard.py -v
"$P" src/regression.py
```

In-session discovery and numerical audit jobs used up to three simultaneous processes. The performance series ran individually. The following tests passed on this host.

- 188 repository tests, zero skips, using an isolated copy with the projection hook installed in the parent process. Its fast branch was invoked zero times there. Those tests cover surrounding behavior.
- Seven focused projection tests including both signed endpoint harmonics, a Bessel tail check, masks, P1–P3, inputs, fallback paths, interrupts, memory exceptions and the −80 dB rule. Three more coverage tests exercised the guard, direct fallback, fault propagation and study schedules.
- Ten broad bistatic configurations, two monostatic configurations and angular sector stress tests as described in [Methods](METHODS.md). The timing and guard scripts require exact repeat field digests within each arm. Variation on a different BLAS or processor should be analyzed, not silently rounded away.

One initial audit attempt lacked a scratch folder. A preliminary sector capture aliased an in-place sum. The direct-output assertion caught it and the capture now returns a copy. Those failed attempts supplied no reported measurements. Verification also identified exactly two extra real scaling vectors per operator for the correction overlay. The final check separately verifies block equality and the 16-byte-per-unknown reservation. The research code does not change runtime admission logic.
