# Reproducing G2D-0057

## Check the publication first

In a clean LF export, run `python3 -I -B verify.py`. It uses the standard library, checks SHA256SUMS, recomputes all five CSV tables from the compact records, compares mesh, excitation and solution fingerprints where available, and checks the suite summaries. This is an evidence consistency check. Independent numerical verification requires fresh solves. No solution arrays, installed software, credentials or local logs are included.

## Prepare an isolated Linux workspace

Use a trusted local clone containing the pinned objects below. Review all scripts before running. Overlays instrument the pinned GHOST sources in memory for one invocation. They are research tools and should never be imported into an application or executed by a task queue. Set REPO and P to absolute paths to that repository and an existing Python environment with the GHOST dependencies. Start with no GHOST overrides or extra Python paths. Use a clean parent directory with a disposable copy of this evidence in a subdirectory named run. Leave the original repositories and all published evidence untouched. Allow several GiB of scratch and at least 16 GiB of memory. Run the 15k reference on its own. Retain any resource refusal.

~~~bash
set -euo pipefail
export P REPO PYTHONDONTWRITEBYTECODE=1 GHOST_2D_MIRROR_LU=0
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
(cd run && "$P" -I -B verify.py)
mkdir exp study pilot lab kit
git -C "$REPO" archive 26237556b2afaa3a93b0e29215744b52ff7bbb63 | tar -x -C exp
git -C "$REPO" archive 0f802f6c6c865bfead62ea69cb7e576017724836 | tar -x -C study
git -C "$REPO" archive 70192d4c196c2fefe194e7c378101eab000f526c | tar -x -C pilot
git -C "$REPO" archive 9ba067122cd18a3858227f4a546b7530c8423b4a | tar -x -C lab
git -C "$REPO" archive 9f84c262075accdf78937785053ebffbbb1bf9a8 | tar -x -C kit
for dir in exp study pilot lab kit;do (cd "$dir" && sha256sum --check --strict --quiet SHA256SUMS);done
mkdir -p pilot/main pilot/local
git -C "$REPO" archive 9031e3af37857db4cd78c330b57722d0f03885a4 tools/GHOST | tar -x -C pilot/main
export G="$PWD/pilot/main/tools/GHOST"
cd run
mv results published
mkdir results work logs
~~~

## Run the experiments

Each command below runs from run. Each arm starts a fresh process. The original host ran independent jobs on other cores and reserved individual CPUs for most timings. For replication run the pairs serially on an otherwise idle machine. Keep the matched ordering. Use a fresh directory after an interruption. The scripts decline collisions for primary runs. After each reference, release.py removes this experiment's batch arrays only after checking the hashes and inclusion in the dense audit. Preserve the field arrays until collect.py completes. The process-local harness suppresses such captures on timing jobs.

~~~bash
bash scout.sh old svd col half both pow fourth flux balanced
"$P" trial57.py contrast100 dense scout
"$P" release.py contrast100 scout
bash packet.sh contrast100 seeds old:0 pow:0 pow:1 old:1 old:3 pow:3 pow:4 old:4 old:5 pow:5
for k in extreme skew750;do
    bash packet.sh "$k" seeds old:0 pow:0 pow:1 old:1 old:2 pow:2
done
for i in 3 4 5;do bash lastseeds.sh "$i";done
bash packet.sh extreme extra
bash transfer.sh ecc stack core loss weak cyl384 cyl768 contrast40 insert35 offsetP2 offset insert
bash held.sh
bash fitpairs.sh contrast100 extreme
bash angles.sh
bash multi.sh
bash big.sh

bash coverage.sh notch shield ramp prism foil offset gap bridge fin lip strips magnet backed insert islands loose finP3 offsetP2
bash rates.sh skew1500 freshstrips freshmagnet freshbacked
bash transfer_check.sh freshstrips freshmagnet freshbacked skew1500
bash confirm.sh

for k in ramp fansmall strips loose;do
    for arm in stock paired light dense;do
        "$P" -I -B ../kit/measure.py "$G" ../auditKit "$k" "$arm"
    done
done
"$P" -I -B ../kit/check.py ../auditKit --threads 1
"$P" -I -B ../kit/test_check.py ../auditKit >results/kit.txt 2>&1
bash sheetperf.sh
"$P" -I -B ../kit/check.py ../auditKit --threads 1 --timing cards

"$P" checks.py >results/checks.txt 2>&1
"$P" scopedtest.py >results/sheet.txt 2>&1
"$P" suite.py nested >results/regression.txt 2>&1
"$P" suite.py >results/norm-suite.txt 2>&1
"$P" collect.py
"$P" -I -B verify.py --write
~~~

The --write mode regenerates local tables and checks the run structure. It leaves the published manifest untouched. Timing, RSS, rounding, BLAS implementation and thread order can vary. In particular, the 15k check compares new dense reference digests with the earlier Linux reference. Investigate any cross-platform mismatch using the same mesh, materials, matrices and convergence checks. A digest mismatch alone does not establish a numerical defect.

The frozen 0056 baseline uses the existing weighted setting and explicit solve guards for nested cases. Base in normrun.py instead uses standard main. The independent sheet harness uses the shipped native binary in all arms. There is no radial kernel build step. Initial scouting used initial.py and the first norm trials used prototype.py. The commands use the guarded versions throughout. The guards leave the measured active positive-rank cases unchanged. See README.md for the negative test that required the latter guard.
