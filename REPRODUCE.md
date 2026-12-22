# Reproduce G2D-0056

The companion branch contains isolated Linux research code and summaries. It contains no replacement binaries or installer. Review the code and use trusted pinned inputs in a disposable directory. The research overlays bind modified copies of functions from those exact local sources within a single solver process. Never use these drivers as a task queue or import them in the application.

## Check the published tables

From the top of this branch, run `python3 -I -B validate.py`. This uses the Python standard library to verify the file inventory and regenerate the tables in memory. It checks identifiers and internal arithmetic. It cannot independently establish the correctness of the solver or recreate raw solution vectors.

## Environment

Linux x86-64, Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1, GCC 14.2, OpenBLAS, Intel Xeon Platinum 8573C, four logical CPUs of quota and 16 GiB cgroup ceiling. RAM scratch was shared with pre-existing files. Peak is per-process ru_maxrss in MiB. It excludes other processes and filesystem cache. A fresh run needs several GiB of scratch, at least 16 GiB working memory and the existing solver dependencies. Use a clean directory for each replication. Run the large reference separately. Do not override failed memory admission.

Use an existing local repository containing these four objects, with REPO set to its absolute path. Set P to an absolute Python path. Export the following in the same shell. Place a fresh copy of this branch in a sibling directory called exp. The shell block assumes Linux CPUs 0 through 3 are available. Change affinities to match the host. All inputs are local.

~~~bash
set -euo pipefail
export P REPO PYTHONDONTWRITEBYTECODE=1 GHOST_2D_MIRROR_LU=0
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
(cd exp && "$P" -I -B validate.py)
mkdir study pilot lab
git -C "$REPO" archive 0f802f6c6c865bfead62ea69cb7e576017724836 | tar -x -C study
git -C "$REPO" archive 70192d4c196c2fefe194e7c378101eab000f526c | tar -x -C pilot
git -C "$REPO" archive 9ba067122cd18a3858227f4a546b7530c8423b4a | tar -x -C lab
for dir in study pilot lab;do (cd "$dir" && sha256sum --check --strict --quiet SHA256SUMS);done
(cd pilot && bash build.sh)
mkdir -p pilot/main pilot/local
git -C "$REPO" archive 9031e3af37857db4cd78c330b57722d0f03885a4 tools/GHOST | tar -x -C pilot/main
cd exp
mv results published
mkdir -p work logs results
"$P" match.py
~~~

## Full research sequence

Run from exp. Run the following groups in order. These commands reproduce the logical dependencies. Timed pairs on the original host shared the CPU quota with separate experiments on other cores. Wall times vary considerably. Each command starts a fresh worker. The solver span in the CSV excludes Python startup. Use the timing series for performance. Dense processes also recheck saved columns and include observer overhead.

~~~bash
for k in cyl768 skew750 contrast100;do
    bash grid.sh "$k" base pair weighted row mild rows
    "$P" compact.py "$k"
done
bash breadth.sh cyl384 offset insert offsetP2 contrast40 insert35 loss ecc stack weak core
bash grid.sh extreme base weighted rows
"$P" run.py extreme guard guard
"$P" run.py extreme dense check
taskset -c 0 bash stress.sh extreme contrast100 ecc
# Release only the captures whose dense verification is now complete.
"$P" compact.py --reference validation extreme contrast100 ecc
bash sheets.sh fansmall ramp strips freshstrips smallcards
bash broad.sh fansmall offset extreme notch fin shield lip prism magnet gap islands bridge loose backed foil
taskset -c 0 bash extension.sh
bash phys.sh
"$P" extend_panel.py
bash confirm.sh
bash off.sh
taskset -c 0-3 bash multi.sh
~~~

For the large skew case, the stock full matrix is assembled for one channel at a time, in the same order on the same mesh. One full operator is about 3.35 GiB. The driver validates excitation and solution digests, checks both far-field potentials against the solver output, evaluates all rows, splits the residual and then overwrites the audit buffer for an independent dense LU. The orientation flag on the LU solve allows the original C or Fortran array to be used without another square copy. This is a reference calculation outside the product planner. If the working allowance is insufficient, the driver stops. The audit is excluded from timing comparisons.

~~~bash
for arm in rows base;do
    taskset -c 2 env SPLIT=1 "$P" run.py skew3750 "$arm" "$arm"
done
taskset -c 2 "$P" audit.py skew3750 base rows
taskset -c 1 "$P" run.py skew3750 scoped calibrated
taskset -c 2 "$P" run.py skew3750 cached cached
bash cached-captures.sh extreme cyl384 core offsetP2 offset loss weak
bash cached-captures.sh contrast100 skew750 contrast40 stack
bash cached-captures.sh ecc insert35 cyl768 insert
taskset -c 1 "$P" run.py cards light light
~~~

Performance and memory screening. Each timing invocation processes all 722 requested columns. The 29,937-unknown case has one fresh observation per arm. The 15,220-unknown case has three ordered triplets, with additional diagnostic runs excluded from the medians. The separate cache captures verify full solutions and were not used as paired timing samples. An interrupted regression run and the second uncached extreme timing were repeated from scratch. The internal name halves denotes a batch cap of 181. That diagnostic changes the partition of angles and does not preserve field hashes.

~~~bash
taskset -c 0 bash rates.sh
for k in contrast100 ecc extreme;do taskset -c 3 bash speed.sh "$k" "4:scoped cached" "5:cached scoped";done
taskset -c 1 bash speed.sh cards '1:together light base' '2:base light together' '3:light together base'
taskset -c 2 bash speed.sh fan '1:light together'
for a in together early release compact blocked halves;do
    "$P" run.py cards "$a" time0"$a"
done
for a in slim light bounded late packed;do
    PROFILE=1 "$P" run.py cards "$a" time0"$a"
done
~~~

The initial integrated overlay intentionally exercises both changes on standard inputs in scratch, and conflicts with the standard truncation policy test. The scoped candidate fixes that scope. Keep the initial failure as a negative control. Do not change the test expectations.

~~~bash
"$P" regression.py integrated >logs/suite 2>&1 || grep -q test_weighted_multi_interface_only logs/suite
"$P" regression.py scoped >logs/scoped 2>&1
GHOST_HMATRIX_EXPERIMENT=weighted "$P" regression.py scoped >logs/weighted 2>&1
"$P" tests.py -v >logs/tests2 2>&1
"$P" cache_test.py -v >results/tests-cache.txt 2>&1
GHOST_HMATRIX_EXPERIMENT=weighted "$P" regression.py cached >results/tests-cached-suite.txt 2>&1
cp logs/scoped results/tests-default.txt
cp logs/weighted results/tests-weighted.txt
cp logs/tests2 results/tests-focused.txt
"$P" collect.py
"$P" -I -B validate.py --write
~~~

Use the clean checkout and the manifest to verify the historical evidence. A rerun produces different times. The original all-row audit also relies on pinned mesh and excitation hashes, so a different numeric stack may stop there. A rerun on different hardware should establish its own paired references and report disagreements. Do not replace the historical outputs.

## Interpretation and coverage

- Each monostatic capture includes 0 through 360 degrees with the repeated endpoint. The default execution uses 256 then 105 incidence columns per channel. Bistatic probes send 24 incident directions to 360 receivers in both channels.
- The base fit uses the solver seed. Two additional fit seeds and held validation streams stress the fit. The parallel stress tag requests two workers inside a one-CPU affinity. The wide tag separately allows CPUs 0 through 3. Neither is a scaling benchmark.
- `compact.py` deletes only locally generated intermediate solution copies after the dense process has checked them. Use it only in the disposable exp directory. Repeated references can cover more than one arm. Do not count repeat checks of the same columns as new geometries.
- `collect.py` rechecks real and imaginary field digests and reconstructs field metrics before publishing compact records. No raw fields, solution arrays, file paths from the machine or prior evidence payloads are required by the offline verifier.
- Implementation notes for reruns include a corrected material index on the extreme fixture, explicit module resolution across pinned inputs and restoration of the double-layer term in the skew reference. No incomplete research attempt contributed a timing or accepted reference.
