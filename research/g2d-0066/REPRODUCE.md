# Reproducing G2D-0066

Use Linux x86-64 in disposable directories. All scripts are research drivers. Inspect them before use. Leave production, Windows and other researchers' branches alone. Keep ample RAM and temporary space. Keep assertions enabled. Use a trusted local repository with the pinned commits available. No checkout, credential, task runner or external service is needed for the offline check.

## Offline review

Run `python3 -I verify.py` from the published g2d-0066 directory. It checks file digests, dimensions, counts, numerical gates, hashes of repeated outputs and selected summary arithmetic. The CSV files are aggregates. This check cannot replace rerunning the solver.

## Build the isolated comparison

The kit is the archived 0061 research implementation overlaid with the frozen 0063 edits. The stock dense reference is built directly from the main snapshot. The 0066 changes affect disposable copies only. Run the shell blocks in one shell. Use a Python with NumPy and SciPy available.

```bash
set -eu
R=$(git rev-parse --show-toplevel)
Q=$(pwd)
D=$(mktemp -d)
P=$(command -v python3)
export P OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
export GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1
mkdir "$D"/{base,prior,logs,linux,win}
git -C "$R" archive 9031e3af37857db4cd78c330b57722d0f03885a4 tools/GHOST | tar -xf - -C "$D"
git -C "$R" archive 2285e103038fd2445e56b25652d153ebfe453f50:research/g2d-0061 | tar -xf - -C "$D/base"
git -C "$R" archive 53fc0fd3f09dfef2336a00cf64a771f64c072363:research/g2d-0063 | tar -xf - -C "$D/prior"
git -C "$R" archive 5aa32d4d181a01993391be775c2f17a8edee072b:research/g2d-0061/results | tar -xf - -C "$D/linux"
git -C "$R" archive c7ab5d28772b40f2caa03c9a063d56078063494b | tar -xf - -C "$D/win"
cd "$D"
mkdir q
cp "$Q"/*.py "$Q"/*.sh q/
mkdir q/results
"$P" q/windows.py win linux >logs/windows.json
cmp logs/windows.json "$Q/windows.json"
(cd base && sha256sum -c SOURCE.sha256)
(cd prior && sha256sum -c EVIDENCE.sha256)
sh base/native/build.sh
"$P" base/build.py tools/GHOST frozen
"$P" prior/build.py frozen final
ln -s tools/GHOST stock
ln -s final/candidate parent
"$P" q/arm.py
"$P" q/lean.py
"$P" base/suite.py lean both >logs/suite 2>&1
```

## Verify each arm independently of its timing

`parent` uses 0063 at 256 columns. `solo` requests a single polarization when a pair is offered. `half` keeps pairing eligible and uses 128 columns. `combo` combines those two interventions. `lean` runs at the original width and keeps pairing eligible. The last arm reuses private QR temporaries. `arm.py` rebatches audit copies only. It cannot change the solution seen by the caller. Each audit checks all 722 delivered columns. The timing driver captures no solution blocks. Each saved timing digest must match its corresponding audit.

```bash
for k in notch insert finP3 extreme; do
  for m in paired solo; do
    "$P" q/profile66.py parent "$k" "$m" diag/"$k"
  done
done
for m in parent lean; do
  "$P" q/probe.py "$m" >logs/final-"$m".json
done
"$P" q/price.py parent >q/results/quotes.csv
"$P" q/campaign.py audit >logs/panel 2>&1 || grep '^FAIL' logs/panel
```

On the measured build, magnet and loose stopped in the reference process at the strict excitation digest assertion. Different widths can change rounding in the excitation. Inspect those stops and the corresponding ref.log before continuing. Never treat an arbitrary failure as a width mismatch. The next command applies to those two cases only when the original mismatches recur. If all reference jobs pass, omit it. Every job runs in its own process. Partial outputs are retained for inspection.

```bash
"$P" q/recheck.py magnet loose
LANES=1 "$P" q/lean_trials.py audit
bash q/physical.sh
bash q/reliability.sh
```

The width recheck uses hard links inside one scratch filesystem. It insists on matching mesh, scene, solution and RHS hashes before the residual test for each group. It also compares the dense references with each other. The campaign deletes generated solution blocks only after successful verification. Use fresh scratch if changing any input.

## Timing and scaling

```bash
bash q/clock.sh
taskset -c 0 "$P" q/cpu.py
"$P" q/scale.py
```

Adapt CPU 0–3 to the available affinity set. The clock lanes rotate then reverse order, two repetitions per case per arm, each with one BLAS and assembly thread. Wall times include interpreter startup and kit loading. Solver time is measured within execution scope. Process peaks use Linux ru_maxrss. CPU seconds in the supplementary two-case study are child user plus system time and include startup. The original jobs overlapped some diagnostics, audits, fault and scale runs. Repeat on a quiet machine to estimate speed. Each large run is a single observation. The storage price test stops after quoting the first real hierarchical mesh. It excludes the 768-unknown tile case. Its four prices are phase model comparisons before adjustments for live allocations. They never authorize a solve.

The 12,654-unknown case needs the separately generated same-mesh 0063 dense reference under `large/wideinsert_16_2.5/`. This review reused the already generated reference with its field and scene digests. On a suitably provisioned host regenerate it from the pinned scripts below, under the original admission checks. If denied, leave the comparison outstanding.

```bash
"$P" prior/large.py
"$P" prior/single.py
"$P" q/report.py
```

The two large references are the two separate polarizations of the nested geometry. There is no new dense solve for the larger ember shape. The report gives that geometry a paired-field comparison only. The ledger with the numerical results is under q/results. Output hashes are not expected to be universal across BLAS versions or machines.

## Comparison conventions

`accuracy.csv` compares fields with the peak of their own dense polarization and counts individual angle/channel violations. Physical and equilibrated maxima use dense coefficients, with the same row scaling as the reference. The dB and phase diagnostics use only samples at least 1e−4 of channel peak. Below that floor the report tracks complex error relative to peak. The diagnostic floor has no effect on acceptance. `percent.csv` gives changes against the median of paired parent measurements for one geometry, with negative meaning lower. `retained_MiB` sums both operators, even when the second is assembled later. It is neither a simultaneous occupancy nor a process peak. The coefficient total divides each shared traversal by the number of targets. Memory tracing in probe.py measures tracked allocation peaks for the sweep, excluding the immutable RHS supplied by the caller. Allocation tracing need not include native BLAS workspace.

Run `python3 -I statistics66.py` in the published folder for grouped summaries. The arm order in each output line is separate, half, combination and QR workspace. For the large reference, the regenerated parent candidate is under final/candidate and the exact archived scripts are in prior. The unmodified main code lives under tools/GHOST. Additional CPU timing data include child process CPU in seconds. Use the 0066 offline check on the original publication only. Local measurements have their own timings and checksums.
