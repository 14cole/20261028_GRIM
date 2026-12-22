# Reproduce G2D-0067

## Check the published evidence

From the published research/g2d-0067 folder run `python3 -I verify.py`. The offline tool needs only the standard library. It checks the manifest, compares hashes for the same input, checks dimensions and numerical limits, and recomputes the timing and memory summaries. The short tables contain no mesh payloads or solution arrays. Rebuilding the matrices and checking the all-row errors independently requires rerunning the numerical jobs.

## Prepare disposable copies

Use a trusted local clone containing the four pinned commits, a Linux x86-64 host, the existing Python scientific environment and a C compiler for the 0061 kernel. Read the archived build scripts before running them. Keep normal resource guards, at least 7 GiB free for each large dense reference and adequate temporary space. Work alone in a fresh temporary directory. Leave all GHOST overrides unset except those below. Starting in the published research/g2d-0067 folder, use one Bash shell with assertions enabled.

```bash
set -eu
R=$(git rev-parse --show-toplevel)
Q=$(pwd)
D=$(mktemp -d)
P=$(command -v python3)
export P OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
export GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1
mkdir "$D"/{base,prior,orig,logs}
git -C "$R" archive 9031e3af37857db4cd78c330b57722d0f03885a4 tools/GHOST | tar -xf - -C "$D"
git -C "$R" archive 2285e103038fd2445e56b25652d153ebfe453f50:research/g2d-0061 | tar -xf - -C "$D/base"
git -C "$R" archive 53fc0fd3f09dfef2336a00cf64a771f64c072363:research/g2d-0063 | tar -xf - -C "$D/prior"
git -C "$R" archive fe7c3c51bd556c1bc8766d3ed4825325c207b967:research/g2d-0066 | tar -xf - -C "$D/orig"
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
"$P" q/build.py
"$P" q/shared.py
```

The copies called early and late differ in when regional operators are compacted. The copy called shared extends late to paired native dielectric operators and requests release of unused heap pages for savings of at least 8 MiB. The extra and lab drivers only add fixture definitions and counters to the pinned test harness. Names in the tables refer to research variants. None is a new user setting.

## Numerical and fault runs

```bash
"$P" base/suite.py shared both >logs/suite 2>&1
"$P" q/security.py shared >q/results/synthetic.json
"$P" q/boundaries.py shared >q/results/boundaries.json
for k in bridge extreme finP3 gap insert loose magnet notch offsetP2 prism shield stack; do
  "$P" q/survey.py parent "$k"
done
"$P" q/campaign.py >logs/audit
"$P" q/validate.py 2 >logs/check
"$P" q/repeat.py >logs/repeat
bash q/physical.sh >logs/physical
bash q/integrity.sh >logs/inject
bash q/constraints.sh >logs/pressure
```

Each audit invokes the compressed variants first, then the stock dense solver on the same scene and mesh. The independent dense solve has angular reconstruction disabled. Four batches cover both channels in angle order. The reference driver checks excitation and solution hashes and applies the dense matrix to the captured solutions before the campaign discards temporary vectors. The primary fit and validation streams match the frozen harness. The three-thread repeat changes both streams concurrently, with the same changes on both arms. It is an additional equivalence check, not an isolation of each variable.

The pressure driver forces the compressed backend with real solver limits in MiB. It compares field digests to the archived 0066 run with the same effective pairing and batch width. Those hashes can vary across numerical libraries. Do not treat cross-host bit identity as a portable guarantee. Test tolerance and investigate any discrepancy.

## Costs and scale

```bash
bash q/clock.sh
taskset -c 3 "$P" q/meter.py scale >logs/scale
taskset -c 3 "$P" q/paired.py scale >logs/scale2
taskset -c 2 "$P" q/quiet.py >logs/single
"$P" q/cross.py 1 3 >logs/cross
```

Map cores 0 through 3 to the cores the host permits. The 12-case timing study uses three lanes and three fresh runs per variant. The original broad runs overlapped with other tests. Run the four-case check alone. Then cross.py starts the two large variants together on different cores and swaps core assignment on the repeat. Run it with enough RAM for both processes. Lanes 0 and 1 refer to the first and second CPU supplied to cross.py. Do not run multiple copies of the same driver in the same output directory. Each timing starts a new process. The timer covers one full solve. The wall column adds interpreter start and exit. CPU is total child process user plus system time. RSS is the process high-water mark. The stage covering packing excludes early assembly work inside store_near. Partner restore includes a full integrity scan. Stages may overlap and are not additive.

Generate the large two-channel dense reference when idle. The original study reused the 0063 dense reference previously generated this way. If admission declines the job, preserve the refusal and report the large dense comparison as unavailable. The other large geometry has a parent comparison only.

```bash
"$P" prior/large.py
"$P" prior/single.py
"$P" q/report.py
```

Inspect q/results. The publication verifier is for the pinned evidence. New wall times, memory readings and host-dependent hashes will naturally produce different files. A partial report can be generated with `"$P" q/report.py partial` after completing the first numerical campaign and survey. Only complete reports should be used for a decision.
