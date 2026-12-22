# Reproduce the consolidated comparison

Use `python3 -I verify.py` inside this published directory to check its inventory, recompute the paired comparisons from the timing table and cross-check the numerical summaries. This needs only the standard library. The summary does not contain the numerical matrices. For independent numerical checks, rebuild with the scripts below. Timings are host dependent.

## Build on a clean Linux x86-64 worker

Start in the checked-out research/g2d-0068 directory of a trusted clone with the four immutable revisions below. Review the build code and scientific fixtures first. The environment must already have GHOST's Python packages and gcc. Use a temporary location with space for transient diagnostic arrays, executable shared objects, four available cores and at least 7 GiB of free memory per large run. Use normal Python assertions, no local overrides and no other workload for reference timings. These are isolated copies. Nothing installs into the product.

```bash
set -eu
R=$(git rev-parse --show-toplevel)
Q=$(pwd)
D=$(mktemp -d)
P=$(command -v python3)
export P OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
export GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1
mkdir "$D"/{base,prior,share,logs}
git -C "$R" archive 9031e3af37857db4cd78c330b57722d0f03885a4 tools/GHOST | tar -xf - -C "$D"
git -C "$R" archive 2285e103038fd2445e56b25652d153ebfe453f50:research/g2d-0061 | tar -xf - -C "$D/base"
git -C "$R" archive 53fc0fd3f09dfef2336a00cf64a771f64c072363:research/g2d-0063 | tar -xf - -C "$D/prior"
git -C "$R" archive 3d2914998a166c7199076f8060cea9c63c0a8587:research/g2d-0067 | tar -xf - -C "$D/share"
cd "$D"
mkdir -p q/results
cp "$Q"/*.py "$Q"/*.sh q/
(cd base && sha256sum -c SOURCE.sha256)
(cd prior && sha256sum -c EVIDENCE.sha256)
sh base/native/build.sh
"$P" base/build.py tools/GHOST frozen
"$P" prior/build.py frozen final
ln -s tools/GHOST stock
ln -s final/candidate parent
"$P" -I share/verify.py
"$P" share/build.py
"$P" share/shared.py
"$P" q/prep.py
"$P" q/engines.py
```

The two alternatives are pinned main (`stock`) and the unchanged final G2D-0067 overlay (`shared`) with both G2D-0059 routines installed in process. Both include the standard native library. The stock path never enables the extra routines. `engines.py` records backend file hashes and changed file names. Compiler and library versions can change native digests. The overlay and all measurement code remain separate from the production checkout.

## Exercise the comparison

The sequence here is deliberately serial for the memory-intensive phases. Choose valid CPU numbers for the host. Keep the same affinity for the two members of a pair. `audit.py` itself uses three light lanes. On a smaller machine reduce its concurrency and document the difference. The standard forced-compression audits have four batches with 256, 105, 256 and 105 columns. Automatic may narrow the batches under the live memory guard.

```bash
"$P" q/audit.py >logs/audit
bash q/start.sh
taskset -c 3 "$P" q/runner.py 10 9 8 7 >logs/high
taskset -c 2 "$P" q/runner.py 1 2 3 4 5 6 >logs/low
bash q/next.sh 0
bash q/next.sh 1
taskset -c 2 bash q/verify_physics.sh
taskset -c 0 bash q/tests.sh
taskset -c 0,2 "$P" q/scaling.py >logs/scaling
taskset -c 3 "$P" q/rerun.py >logs/retry
taskset -c 3 "$P" q/finish.py
taskset -c 1 bash q/capture.sh >logs/endpoint
taskset -c 0-3 "$P" q/reference.py
"$P" q/evidence.py
```

The published timing campaign used independent lanes on cores 0 and 1 for the two halves of the compressed panel. Each moved on to its material sweep and Automatic panel once its initial comparisons finished. Cores 2 and 3 processed the lower and upper airfoil frequencies respectively. The low lane then ran the independent controls and the high lane checked for earlier admission failures. Some of this work overlapped. A live memory guard can turn an attempted run into a refusal under contention. For that reason the reproduction commands favor serial execution. The cgroup v2 headroom check in `range.py` assumes a numeric memory.max. It controls dispatch only. The production memory guards remain in effect in every run.

The runner refuses to replace a log or cost receipt. Resume from an interrupted study in a new directory if an output is incomplete. `rerun.py` only repeats a previously refused frequency with the original settings and creates new receipts. `finish.py` is a final serial check for any remaining memory refusals. Never use a lower accuracy setting to recover a refusal. Preserve all failures. `evidence.py partial` is an interim aggregation command for incomplete runs. Run the final aggregation without that argument.

For the published run, the first 10 GHz coating capture returned the expected field but its harness assumed four batches and stopped after solving. The guard had narrowed the width to 13 angles, giving 56 batches for both polarizations combined. The corrected harness verifies each width, both halves, the complete set of 722 columns and the field digest. It uses a separate capture directory and asks the dense replay for the observed maximum batch width. The original failed capture is excluded from all timing and accuracy statistics.

The endpoint script captures one full set of Automatic solutions at 10 GHz for each new material fixture. Each repeated field digest has to match the timing trial first. The last two dense controls multiply the main matrix by the saved solution blocks, check the incident columns, and compute both backward errors. These control times include additional verification work and do not enter speed comparisons. The first airfoil reference uses a single thread. The remaining direct references use four. `scaling.py` separately repeats the second member of each family on two threads. All other solver runs use one thread unless the unit tests set their own options.

## Interpreting the tables

- `clocks.csv` gives per-process wall time, CPU time, solver time, stage timers and peak RSS in MiB. Wall time includes process launch, imports, field validation, compact output and exit. The solver timer covers the public solve call and its execution scope. Some profile stages nest. Do not add stage timers to obtain wall time. Operator storage sums polarization records and can exceed the simultaneous memory requirement. Geometry evaluations divide shared queries by the reported sharing multiplicity. Missing compression counters on dense runs are zero.
- `pairs.csv` compares the two returned complex fields and gives percentage changes from main for time and memory. Negative changes are savings. Empty percentages have a zero denominator. `cases.csv` takes the median of the three paired percentage changes, with endpoints and win counts. `families.csv` takes the median across two cases. `sensitivity.csv` weights the eight families equally by taking their median. It also shows the second member of each family, the panel without the foil, and every leave-one-family-out result. The second members are historical transfer cases previously seen in development.
- `sweeps.csv` sums successful cold process times across ten independently meshed frequencies. It reports peaks as maxima and includes separate failed wall times. A refused process contributes no field. `requests.csv` instead records one public API request covering three frequencies. Each frequency row repeats the total for its request.
- `audits.csv` records all-row backward errors using main's dense matrix, the original incident columns, dense factor scaling and each compressed solution. Source scene, discretization and incident arrays are checked for equality. The solution digest combines the four hashes of captured solution blocks. `vs_dense.csv` compares actual timing outputs with dense fields where available. The dense controls explicitly solve every incident column. `references.csv` lists extra dense controls for the broadband tests.
- Complex errors are absolute complex differences divided by the reference peak separately for VV and HH. Above or at a relative amplitude of 1e-4, report the maximum absolute difference in dB and wrapped phase in degrees. Below that level use absolute error relative to the channel peak. Near a zero, phase can be undefined. The supplementary 1e-5 dB, 1e-5 degree and 1.75e-11 dark-region checks remain research metrics. Null probes normalize separately for each incidence. The general bistatic table normalizes across its incidence and observation grid per polarization.
- `series.csv` uses G2D-0061's two-interface cylindrical harmonic expansion at 1 GHz. The outer and inner radii are 0.1 and 0.045 m with relative permittivities 3.4−0.08i and 100. Compare truncations at orders 24 and 32. `bistatic.csv` checks reciprocal incidence and observation pairs and scattering divided by extinction. The latter should approach one on lossless targets and remain bounded by one on passive lossy targets, up to discretization and angular quadrature. `nulls.csv` deliberately approaches scattering zeros using the frozen G2D-0061 points. These cross-checks cover a subset of the portfolio.
