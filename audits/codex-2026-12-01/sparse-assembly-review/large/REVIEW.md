# Shipping list-tolerance experiment on a 13,938-unknown body and the distributed airfoil

The fixed native compressed operator can ask for fewer coefficients on its first pass when the list tolerance is loosened. That first-pass number alone gives the wrong performance answer. On the large mixed input a looser operator was rebuilt against the exact sampled equations and the complete job ultimately refused. On the 2 GHz airfoil the same setting built twice and then published. Both paid for more total coefficient requests than the release configuration.

## Setup and meanings

The large fixture is Claude's mixed coating, bare conductor, junction and detached dielectric at 24 GHz, 40 PPW, P1 and 13,938 unknowns. The transfer case is the byte-identical distributed `airfoil.geo`, 350 drawn segments in inches, at 2 GHz on the same fixed P2 coarsening-eight mesh as the earlier general speed study, 1,966 unknowns. Each run requested all 180 incident directions and both polarizations, used one CPU and the release Linux libraries. Separate fresh jobs paid for operator construction, inverses, conditions, residuals, retries and field export. Baseline used the native builder directly. The observation wrapper stores counts after each assembly and performs no per-query work.

The shipping list target is 1e−12 and the sampled operator gate is 1e−11. The mild change uses 3e−12 with that release gate unchanged. The wider change uses 1e−10 and relaxes only the operator gate to 1e−9. The shipping 1e−12 exact-sample backward-error check for the solution still applies. These numbers belong to different numerical tests. The mesh-dependent angular field errors were scored separately. [Exact driver](job.py) · [Raw-field scorer](score.py)

## The largest mixed case

- **Shipping** requested 54.559 M coefficient positions on the shared first operator and published. Its physical field differs from Claude's higher-order reference by about 6.7e−5 TE / 6.0e−5 TM. This is a fixed-mesh solve.
- **3e−12** requested 50.039 M, a reduction of 8.28%, and published with TE/TM changes of 6.40e−11 / 7.90e−11 against shipping. Its sampled physical/scaled operator readings stayed below 5.19e−12. Exhaustively checking all 246 far lists (182,954,936 logical positions, both polarizations at each position) found no individual list above 1e−11 in either scaling. Contributions from different levels add on the same equation. The largest complete far-row discrepancy was **1.2784e−11**. One TE row in physical units, two TE and five TM rows in dimensionless units exceeded 1e−11. The released gate checks selected full rows. A guarantee on every row would be a different contract.
- **1e−10 with the experimental 1e−9 gate** constructed the first operator in 42.220 M requests and then rebuilt one polarization using 46.133 M more. These are logical coefficient positions; the first build serves both channels and the retry serves the one undergoing the solve. Exhaustive comparison of the first operator found 205 of 246 lists over the old 1e−11 threshold in at least one channel/scaling. All stayed within the experimental 1e−9 limit; the largest accumulated row was 4.99e−10. After roughly **350 s** it refused with exact-sample solution backward error **1.44e−12**, above the unchanged 1e−12 limit. The user would have received no field on this explicit Compressed job. A separately requested Dense retry was not needed to determine this outcome and was not charged as if it had occurred.

The two release jobs took **210.08 and 206.23 s**, median 208.15 s. The two mild jobs took **210.39 and 254.28 s**, median 232.34 s. The returned fields reproduced across repetitions. The mild setting reduced peak tree RSS from about 1,914 to 1,853 MiB. Host and CPU variability limit any precise runtime comparison. These complete jobs supply no evidence for the 20% speed goal.

The standalone exhaustiveness audit retains the error accumulated on every ordered row along with the sampled row indices, per-list maximum, and native scale factors. The baseline full-field and angular references come from new fixed production jobs and the original archived finer native and diagnostic Nyström fields. Archive validation tables and final timing summaries appear alongside this report. [Exhaustive operator driver](audit.py) · [Cost and accuracy data](summary.json)

## Airfoil transfer at 2 GHz

| List / operator policy | Complete wall time | Coefficient requests, by construction | Worst complex change from shipping |
|---|---:|---:|---:|
| Shipping | 20.66 s | 2,407,494 | reference |
| 3e−12 / 1e−11 | 19.74 s | 2,339,330 | 3.74e−12 |
| 1e−10 / 1e−9 | 25.87 s | 2,169,634 + 2,356,993 | 3.13e−11 |
| Same-mesh Dense | 13.06 s | direct matrix | 6.33e−13 |

The original and mild arms built once. The wider policy published only after paying for a tighter build at 1e−11. Exhaustive initial-build checks covered 26 lists, comprising 2,717,318 requested positions. The mild operator's largest all-row discrepancy was 3.12e−12. Twenty-four wider-policy lists exceeded the old 1e−11 threshold in at least one channel or scaling. The largest accumulated far row was 1.06e−10 relative to the scaled operator norm, within the experimental 1e−9 threshold. These are same-mesh checks against native Dense and an exhaustive oracle, not a new spatial-accuracy reference for the airfoil. Costs are single trials on this geometry. The given 15 GHz airfoil is much larger and was not timed here.

## Limits and reproduction

Four CPU-equivalents were shared by independent jobs in this Linux session. The mixed baseline's first run began on CPU 3 and was moved to CPU 4 early in the run. Later runs used CPU 4; the airfoil jobs ran on CPU 3. Compare actual request counts, fallback and fields along with wall and worker CPU time. Only some runs had independent CPU accounting. The isolated exhaustive jobs deliberately stopped after the first operator. Their timings include direct reintegration and do not contribute to the complete-solve cost. All diagnostic fields and refusals are in the archive. Windows and a physical 32 GB desktop were untested.

Set GRIM_ROOT, SPARSE, PYTHON and BENCH_CPU according to the root guide. From a clean extraction with an empty writable results folder run:

```bash
taskset -c "$BENCH_CPU" bash series.sh
taskset -c "$BENCH_CPU" bash audit.sh
taskset -c "$BENCH_CPU" bash foil.sh
"$PYTHON" score.py
```
