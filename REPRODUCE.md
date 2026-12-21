# Reproduction and verification

This standalone research branch contains no product patch. For an offline check, first review the source, then run these commands in the root of a clean LF checkout using Python 3.10 or later.

```sh
sha256sum --check --strict --quiet SHA256SUMS
python3 -I -B verify.py
```

The checker follows reference IDs to recorded dense audits, validates the input, excitation and result digest relations, and recomputes counts, timing deltas, block and series checks. It cannot reconstruct a matrix from evidence hashes. Fresh solves require a separate working copy. No network, Windows session or orchestration service is used by the experiments.

## Environment

Linux x86-64 with GHOST's existing scientific environment and shipped native libraries. Use a fresh scratch directory with at least 10 GiB available, 16 GiB or more RAM and a clean shell without other GHOST settings. The 12k dense reference needs a 13 GiB solver allowance. The runs used a four-core quota, logical CPUs 0 through 4 visible, CPython 3.13.5, NumPy 2.4.6, SciPy 1.17.1. Adapt affinity arguments to the lab host and record them. Use a preexisting local repository containing both pinned commits. Inspect all scripts before running. Research hooks in localfix.py and prefit.py instrument in-memory copies of the pinned functions and check the source hash. Preserve the source blob's original line endings.

Set REPO to that local repository, P to the Python executable and PRIOR to the separate directory for the G2D-0049 kit. Run the numerical commands below in a new export of this kit. They create scratch files, and collect.py will regenerate the results tables there. Never rerun over an active export.

```sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1 P
mkdir main local data raw enhanced/main enhanced/local enhanced/data enhanced/raw
git -C "$REPO" archive 9031e3af37857db4cd78c330b57722d0f03885a4 tools/GHOST | tar -x -C main
cp -R main/tools enhanced/main/
cp probe.py wing3.py trial.py shapes.py cases.py live.py live_tests.py enhanced/
"$P" -B checks.py
(cd main/tools/GHOST && "$P" -B -m unittest discover -s tests)
"$P" -B live_tests.py local
(cd enhanced && "$P" -B live_tests.py energy)
```

The unadapted runner suite.py is retained solely to diagnose the original failed test hooks. The numerical jobs use fresh imports without test replacements. The live adapter restores module lookups so injected faults also reach the instrumented assembly. The energy operator witness uses these live bindings. No product file is edited.

## Core and stress cases

```sh
while read -r k; do bash runs.sh "$k" stock0 local0 dense0; done < plan
for k in contrast40 contrast100 insert35 backed35 shift skew750; do bash variant.sh "$k" 1; done
bash energy.sh 0 1
bash energy.sh 1 3
"$P" -B live_match.py local
"$P" -B live_match.py energy
mkdir data/skew3000
"$P" -B trial.py skew3000 local 0 data/skew3000 local0
"$P" -B trial.py skew3000 dense 0 data/skew3000 dense0 2
for n in 384 768; do
    for m in stock energy local weighted dense; do "$P" -B circle.py "cyl$n" "$m"; done
done
"$P" -B annulus.py
```

All small compressed jobs use a 2 GiB allowance. Small dense jobs use 5 GiB and direct excitations. The 12k compressed job uses 3.4 GiB. The seed draw starts at 4100500, or 7300100 on skew. The fit seed is unchanged. All returned solution blocks were checked through dense matvecs. The energy runner repeats the entire dense diagnostic if its run differs from stock in any comparison key, including coefficient counts. The original helper used an assertion to request this extra solve. The packaged helper uses a nonzero exit for the same condition. Matching full solution, excitation, geometry, mesh and field hashes permit exact reuse of the stock dense comparison. A repeated dense control has to agree with the first. If different BLAS libraries move the last bit, investigate that change as a new run.

## 8 GHz operator, field and replay

Use [the previous investigation](https://github.com/14cole/20261028_GRIM/blob/37c28d75f5dae719b6170c4acdd670266a87a8b7/REPRODUCE.md) for the original physical controls and failing matrix. In a separate fresh PRIOR directory export that exact commit. Follow its numerical setup and nested-body commands through report.py physics and run wing3.py stock 2 there. This supplies local/source0, source1, mesh750, mesh1500, ref, s, w, tail and foil-stock. The two reference arrays for the failing list include the exact coefficients and scaling. They are intentionally excluded from Git. Replays verify hashes, block membership and the middle rows against fresh coefficients.

```sh
"$P" -B fox.py guard
(cd enhanced && "$P" -B fox_live.py energy)
"$P" -B replay.py "$PRIOR/local/foil-stock"
"$P" -B replay_rms.py "$PRIOR/local/foil-stock"
"$P" -B transfer.py guard
"$P" -B transfer.py tenth
(cd enhanced && "$P" -B transfer.py energy)
```

The 8 GHz control tightens the SVD fraction by a factor of ten globally. The original stock operator was observed at rejection. No rejected solve returns fields here. The focused probes use two assembly threads, the end-to-end comparisons one. Draw 1108550776434041670 is fixed to reproduce the earlier failure. Replay uses seeds 20261017 through 20261034 and initial rank guesses 8 through 104. Replay reconstructs the scaled reference array and can differ in rounding from native assembly. The outcome is the maximum contribution of this list to a scaled row over the full grid. It is distinct from a global operator check or a solution error.

## Timing and reduction

```sh
"$P" -B times.py 0 0 > lane0.log
"$P" -B times.py 2 1 > lane1.log
"$P" -B crossbench.py 0 1 > ab0.log
"$P" -B crossbench.py 1 2 > ab1.log
"$P" -B controlled.py 0 0 > q0.log
"$P" -B controlled.py 1 3 > q1.log
for i in 0 1 2; do "$P" -B fitbench.py "$i" > "fit$i.log"; done
"$P" -B collect.py "$PRIOR/local"
"$P" -B -c 'import verify; verify.validate()'
```

Commands above serialize the lanes for portability. Original timing ran the two lanes of each study together and all three prefit lanes together. The initial crossbench lanes and the local study shared CPU time with diagnostics. The controlled repeat used two dedicated affinities with no other research jobs. Each trial starts a new child process, checks the field digest, coefficient count, rank, storage and sampling statistics against its own audited run, and records the parent wall time separately. The local campaign rotates cases and balances order across cases. The other paired campaigns reverse order for each case. Results from alternative hosts belong in a new record with its own hashes. Only the unmodified publication can pass the original checksum inventory.
