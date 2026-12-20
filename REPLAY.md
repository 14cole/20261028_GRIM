# Replay and limits

[Analysis](README.md) · [Methods](METHODS.md) · [Conditioning](CONDITION.md)

Research only. Read the harness and inspect the pinned sources first. No product checkout is required. Use independent scratch with ample RAM and disk space. GHOST 2D native dependencies, Python 3.11+, NumPy and SciPy are required. The measurements used Linux x86-64, Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1, one thread per process and no mirror LU. Four CPUs and 16 GiB were available. Independent cells overlapped.

## Pins

- [Product source](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4)
- [Two overlays](https://github.com/14cole/20261028_GRIM/tree/52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14/benchmarks/ghost-2d-interface-controls-9031e3af)
- [Original ellipse and guard](https://github.com/14cole/20261028_GRIM/tree/9297c412e911e7ac553978283a20c6708900c6ed/compression)
- [Prior material harness](https://github.com/14cole/20261028_GRIM/tree/b8678b72958ee6792b466c86fb0a0a0cb0c5bf6c)
- [Independent review decisions](https://github.com/14cole/20261028_GRIM/blob/964d58d32dea9009ca894e7ce50f49d704061bae/orchestration/completed/MATERIAL-REVIEW.md)

Use a clean evidence copy. The offline check is `python3 -B src/verify.py`. It validates checksums, paired matrix and field records, direct and transpose projection consistency, summary tables, estimator lower bounds and stream-zero consistency. The temporary coefficient blocks, matrices and factorizations were not published. The independent all-row contractions and estimates require new solves to reproduce from scratch.

## Setup

Set HERE to the absolute path of this evidence directory. In a scratch repository clone containing the pinned commits, use Bash. Inspect the outputs of the checksum step before applying the two overlays. Use local temporary space with several GiB free per batch. Keep all outputs outside the published tree.

```sh
set -eu
unset PYTHONPATH STUDY_VARIANT ALLOW BALANCE STUDY_REPAIR
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export STUDY_WORKERS=1
LAB=$(mktemp -d)
mkdir -p "$LAB/base" "$LAB/run/data" "$LAB/run/transfer" "$LAB/run/conditions"
git archive 9031e3af37857db4cd78c330b57722d0f03885a4 tools/GHOST | tar -xf - -C "$LAB/base"
git archive 52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14 benchmarks/ghost-2d-interface-controls-9031e3af | tar -xf - -C "$LAB"
PRE="$LAB/benchmarks/ghost-2d-interface-controls-9031e3af"
cd "$PRE"
echo 'adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c  01-qr-correction-recovery.patch' | sha256sum -c -
echo '2576b11228b916c2c0af1af88c3c9a5ee226296468c025db4eecaf468fa2ca71  06-weighted-interface-correction.patch' | sha256sum -c -
cd "$LAB/base"
git -c core.autocrlf=false apply --whitespace=nowarn "$PRE/01-qr-correction-recovery.patch"
git -c core.autocrlf=false apply --whitespace=nowarn "$PRE/06-weighted-interface-correction.patch"
cp -R "$HERE/src" "$LAB/run/"
cd "$LAB/run"
python3 src/configure.py "$LAB/base" "$LAB/trial2"
python3 src/localize.py "$LAB/trial2" "$LAB/focused"
```

## Solver and diagnostic runs

The harness keeps one baseline per matched group. The study used three compressed processes at a time for initial and inner, two for channel and one for the two additional transfer groups. For reproducible timing, run sequentially. Each child starts fresh, with threads pinned. Runtime differences under concurrent load are only indicative. The consolidated runner includes all condition and material fixtures, unlike the earlier separate copies. Trial arms use only the switches listed in their own spec. All groups refuse an existing destination folder.

```sh
cd "$LAB/run/data"
export TRIAL_TREE="$LAB/trial2"
python3 ../src/launch.py initial f32,32,base f33,33,base f36,36,base f34,34,base f35,35,base f37,37,base
python3 ../src/launch.py inner i32,32,inner i33,33,inner i34,34,inner i35,35,inner i36,36,inner i37,37,inner
export TRIAL_TREE="$LAB/focused"
python3 ../src/launch.py channel t33,33,tmhalf a33,33,allhalf t32,32,tmhalf t34,34,tmhalf t36,36,tmhalf q33,33,tmquarter
cd "$LAB/run/transfer"
for shape in petal split
do
    python3 ../src/launch.py "$shape" f43,43,base t43,43,tmhalf a43,43,allhalf i43,43,inner
done
cd "$LAB/run/conditions"
export TRIAL_TREE="$LAB/trial2"
python3 ../src/condition.py petal_850_{800,704,736,752,760,768,784,688} petal_820_760 petal_900_760 split_850_800 twins_730_704
python3 ../src/condition.py circle_400_2208
cd "$LAB/run"
python3 src/reseed.py petal_850_768 petal_850_800
python3 src/analyze.py
python3 src/tables.py
python3 src/economy.py
(cd src && python3 -B -c 'import verify; verify.validate()')
```

The final check validates this replication's internal consistency and tests the originally observed seed pattern. If the latter changes, retain all results and report that difference. Direct field files, checks and raw metadata are under data and transfer. CPU times in condition.csv are probe measurements, not whole-solve costs. All 361 field samples per channel were audited for fit comparisons. Conditioning-only runs use three incident directions. The 64-stream sweep varies diagnostic probes only, with the same material and mesh.

Uncovered here are native Windows, energy and reciprocity checks, convergence to an exact solution for the displaced core, compressed condition estimator probe timing, tight resource limits, higher polynomial orders, other production configurations and large electrical sweeps. The experimental accuracy screens are additional evidence only.
