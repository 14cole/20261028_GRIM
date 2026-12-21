# Reproduce G2D-0054

Read [the conclusions and limits](README.md) first. The branch contains research drivers and compact summaries. The solver, third-party libraries, raw solution vectors and generated native library are excluded.

## Offline check

From the top of a fresh evidence checkout, run `python3 -I -B verify.py`. This uses only Python's standard library. It checks the SHA-256 inventory, recomputes the paired and family scores, and checks consistency including known misses. It cannot regenerate the raw vectors, determine physical accuracy independently or certify the hardware. The raw rerun below is a separate step.

## Rerun on Linux

Use a disposable parent directory containing this checkout as `study`. Set REPO to an absolute Git repository path containing the three immutable commits below and P to an absolute Python executable in an existing GHOST environment. A matching workstation needs GCC and the shipped Linux libraries. See [host hashes](results/host.json). Allow at least 16 GiB RAM and 16 GiB scratch. Run the full-row checks separately, one at a time. Adjust CPU IDs in the drivers and commands for available cores. Use a fresh directory on every rerun. Existing result files are protected against accidental reuse in most solve drivers.

~~~bash
set -euo pipefail
: "${REPO:?local repository}" "${P:?absolute Python path}"
export P PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export GHOST_2D_MIRROR_LU=0
(cd study && "$P" -I -B verify.py)
mkdir pilot lab
git -C "$REPO" archive 70192d4c196c2fefe194e7c378101eab000f526c | tar -x -C pilot
git -C "$REPO" archive 9ba067122cd18a3858227f4a546b7530c8423b4a | tar -x -C lab
(cd pilot && sha256sum -c --strict --quiet SHA256SUMS && bash build.sh)
mkdir -p pilot/main pilot/local
git -C "$REPO" archive 9031e3af37857db4cd78c330b57722d0f03885a4 tools/GHOST | tar -x -C pilot/main

# Recreate the older immutable solution captures used here. Leave lab/results in place.
cd lab
sha256sum -c --quiet --strict SHA256SUMS
bash batch.sh 0 0
for k in shield15 magnetic cards skew3750;do
    for a in base radial direct;do "$P" -B controls.py "$k" "$a";done
done
"$P" -B pairs.py magnetic 0 1 3
"$P" -B pairs.py skew3750 1 1 3
cd ../study
mv results archived
mkdir -p work logs results
export TMPDIR="$PWD/work"
export CAPTURES="$(cd ../lab/work && pwd)"
bash audit.sh ramp notch magnet offset backed islands bridge shield strips
bash audit.sh fin lip prism foil insert gap loose
bash dual.sh smallcards freshstrips
bash more.sh
bash large.sh
"$P" -B timings.py far notch magnet backed offset islands shield ramp bridge
"$P" -B timings.py far fin lip gap
"$P" -B timings.py far strips insert foil
"$P" -B timings.py far loose prism
for k in smallskew3750 skew3750 smallmagnetic magnetic smallshield15 shield15 smallcards cards;do
    "$P" -B full.py "$k"
done
bash extra.sh
bash shell.sh
bash physics.sh
bash robustness.sh
"$P" -B spot.py fan
"$P" -B spot.py shell
for mode in unit base lean adj together;do "$P" -B suite.py "$mode" >"logs/suite-$mode" 2>&1;done
"$P" -B collect.py
"$P" -B summarize.py
"$P" -I -B verify.py --regenerated
~~~

The commands are serialized for convenience. Each actual timing series used a single logical CPU, with other series, tests or reference work running in separate processes under a shared four-CPU quota. No dedicated desktop timing was performed. The second group of eight geometries used three lanes. Timings include the observed load variation. Within each group the order follows [timings.py](timings.py) using the four argument lists above, and [pairs.py](https://github.com/14cole/20261028_GRIM/blob/9ba067122cd18a3858227f4a546b7530c8423b4a/pairs.py) for the large material pairs. For large strip runs, order was stock first, combined first, stock first. Do not compare timings across unrelated experiments.

The original scale captures had already been generated during G2D-0052. These were reused after digest checks. The full audit rejects a changed mesh, excitation or saved solution, and compares small-case audit maxima to the archived full dense results. If the platform cannot reproduce these hashes, record the discrepancy and rebuild the references separately before attempting a numerical comparison. Never silently relabel a different capture as the archived result. The primary table depends on the first dense audit except for ramp and strips, where a second dense run includes the added candidates. The script expects a single physical run directory per name.

## Reading the records

- The [trial harness](https://github.com/14cole/20261028_GRIM/blob/70192d4c196c2fefe194e7c378101eab000f526c/trial.py) defines frequency, fixed seed stream, native options, angle order, dense RHS controls and per-column comparisons. The [shape generator](https://github.com/14cole/20261028_GRIM/blob/70192d4c196c2fefe194e7c378101eab000f526c/shapes.py), [scale recipes](https://github.com/14cole/20261028_GRIM/blob/9ba067122cd18a3858227f4a546b7530c8423b4a/large.py), [new controls](extension.py) and [transfer tests](transfer_checks.py) define the input data. Each actor uses a fresh process. No production file is edited.
- The standard experiments use P1 global sizing, 361 monostatic angles inclusive of 0 and 360 degrees, TE and TM with both output channels, 256 and 105 column batches, standard compression and the shipped resource checks. For the 16-case panel and cards, the study forces hierarchical compression with 2 GiB and uses 5 GiB for dense controls where run. Material timings from the scale driver use Automatic with 3.5 GiB. The new fan and shell probes use Automatic with 5.5 GiB. All delivered compressed arms used cpu_hmatrix. The separate physical controls cover four bistatic cases, an analytic cylinder and P2 fallback.
- Times are seconds, RSS and operator sizes are MiB. In audits and scale, solver time includes coefficient capture. Only the dedicated timed processes in timings.csv omit captures. Wall includes interpreter launch, exit and instrumentation. Stages can overlap, especially operators and assembly. Queries are geometry coefficient requests summed across channels divided by the reported shared target count. They are an accounting proxy for work. Rank is the largest reported operator rank. The observations do not determine the peak location inside an allocator. Repetitions require matching field hashes and assembly metadata per arm. For the transfer tests, the final two numbers in an arm name encode the seed index and thread budget.
- The manifest files preserve validation streams, batch hashes, dispatch counters and quality decisions. For the 16 primary geometries and all monostatic dense controls, [collect.py](collect.py) checks saved arrays and the comparisons made in the original dense process. The four entries per arm in each full-row JSON batch are the maximum physical and equilibrated residuals, then counts above their two limits. SHA-256 inventory verification is disabled only by the explicit regenerated mode, since seconds and hashes may differ on rerun.
- Recorded events on the inactive fuse and combo arms show why adding a primitive cache alone was insufficient. The all-sheet cases needed a partner request. Empty and fallback calls keep the existing code path. Events are diagnostic counters, and the overlays are process-local experiments without a production switch.
