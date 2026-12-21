# GHOST 2D · Multi-geometry panel v1

[Research priorities](../../ROADMAP.md) · [Validation contract](../../validation/BREADTH.md) · [Benchmark scorecard](../../validation/SCORECARD.md)

Use this **Linux CPU screening experiment** to compare the isolated native P1 candidate with pinned main. The geometry generator is reusable independently. Scoring here deliberately requires byte identity and actual candidate activation for this particular optimization. A future change in formulation or backend needs a separate comparison with the same workload, full-row checks and an explicitly justified equivalence rule.

## What is covered

Each row has equal influence at the family level. [shapes.py](shapes.py) resolves all coordinates, units, sizing, materials and frequencies. The first and second members differ geometrically. The second set measures transfer within the panel. All cases are visible and none is a blind external test.

| Family | First member | Second member |
|---|---|---|
| PEC | Reentrant notch | Slender skew fin |
| Surface impedance | Lossy shield | Different complex impedance and concavity |
| Floating sheet | Linear impedance taper | Two unequal, disjoint strips |
| Dielectric | Lossy irregular prism | Concave magnetic material |
| Coated conductor | Original airfoil.geo in inches | Eccentric IBC backing in metres |
| Nested media | Offset magnetic inclusion | Triangular dielectric in a magnetic shell |
| Multiple bodies | Unequal solids with 0.2 mm gap | Three dissimilar separated solids |
| Sheet and dielectric | Connected bridge | Detached bent card |

Use only trusted, reviewed scratch trees. No code is loaded from a board entry. The panel has no autonomous dispatch. All writes are local. The harness neither downloads tools nor edits product files. Reserve several GiB of free working memory and scratch space. Stay within the host allocation.

## Linux reproduction

Set REPO to a local repository including the pinned main commit, KIT to a clean export of [75cf5080](https://github.com/14cole/20261028_GRIM/tree/75cf508037fb066acd70e484462b5127968b49d8), PANEL to this folder, P to the absolute interpreter path and R to an empty private directory on an executable volume. Review the source patch and build helper before running them. Use Bash, Python 3.13, NumPy 2.4.6, SciPy 1.17.1 and the existing GHOST Linux C toolchain. Work on a quiet host. TMPDIR must be writable.

```bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
mkdir "$R/base" "$R/trial"
git -C "$REPO" archive 9031e3af37857db4cd78c330b57722d0f03885a4:tools/GHOST | tar xf - -C "$R/base"
cp -R "$R/base/." "$R/trial/"
echo "f99bd39ff1f7e612202c07bb5fd705630ea3c93eba9ccfbe142977d6cefdfa85  $KIT/native-p1.patch" | sha256sum -c -
(cd "$R/trial" && git apply -p3 --whitespace=nowarn "$KIT/native-p1.patch")
"$P" -IB "$KIT/src/compile.py" "$R/trial"
cd "$PANEL"
"$P" -B test_panel.py
"$P" -B panel.py "$R/base" "$R/trial" time "$R/time.gz"
"$P" -B panel.py "$R/base" "$R/trial" audit "$R/audit.gz"
"$P" -B score.py "$R" --write
"$P" -B score.py "$R"
```

Every measurement starts a fresh interpreter. One solution runs at a time. The clock starts after input construction and imports and includes solver, field production, condition estimation and validation. This is solver wall time. Customer-visible latency and process-tree memory require the separate sweep experiment. RSS is the maximum resident set of the single process, in MiB. Assembly uses the operators stage. Other stage timers can overlap. Values in the numerical audit are excluded from timing.

The three rounds rotate case order by five and reverse the arm order for each case. Every solve uses P1, global mesh sizing, one assembly and BLAS thread, 5 GiB allowance, no mirror LU, 256+105 columns in both polarizations and 0 through 360 degrees inclusive. The automatic factorization must resolve to CPU dense in this cohort. No symmetry assumption. Strict quality checks are enabled. Trials compare two uninstrumented timing arms. A separate pass measures activation, captures the solutions and repeats the original dense assembly with direct right-hand sides, matching actual mesh, right-hand side and result digests. The reference evaluates both residuals on every equation for every returned column. The two automatic arms must match exactly, including the captured solutions, while direct RHS comparison uses the scorecard thresholds. Same-mesh agreement cannot establish physical convergence by itself.

Raw files are exclusive-create gzip JSON lines. Keep incomplete output if interrupted. Verify sources before restarting an incomplete series with fresh output paths. A failed or incomplete run has no passing score. Retain the failed attempt and reason. No cross-host pooling. The [offline verifier](score.py) checks completeness, orders and numerical evidence and regenerates the summaries. It does not repeat the solver, authenticate raw inputs, or grant release approval.
