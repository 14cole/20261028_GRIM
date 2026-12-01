# One inaccurate partner list explains the Automatic field discrepancy

Claude's Automatic comparison used 1,258 physical panels on both rungs. The controller changed basis order from P2 (3,501 unknowns) to P3 (5,247 unknowns). On both rungs the nested construction misrepresented the same cluster's far interactions. Replacing that single list by independently requested coefficients removed almost all of the resulting difference from same-mesh Dense. The shipping Compressed builder agreed with Dense on both rungs.

## Method

We executed the public Standard certified monostatic solve on Claude's mixed body at 24 GHz and 40 submitted points per wavelength. The jobs used 180 views at 2° increments, both channels, one CPU and the release numerical libraries. We retained each rung's fields, conditions, residuals and final controller metadata. A SHA-256 fingerprint of the physical nodes, ordered element connectivity including interface and material tags, as well as the tree permutation and sampled rows, matched across the two builders and the substitution control at each rung. A separate native Dense Automatic solve selected the same rung sizes. Separate same-mesh Dense coefficient comparisons using the regional assembler provide a control for the accuracy of the coefficient query itself. [Oracle checks](../oracle/REVIEW.md)

For every stored far list on both rungs and in both polarizations, we evaluated all columns over batches of at most 32 rows. We measured the physical absolute row-sum discrepancy divided by the physical operator norm and the dimensionless row-sum discrepancy in the solver's own row/column scaling. We retained the error accumulated over all far interactions on every physical equation. The 1e−11 release check uses exact sampled rows including the applicable near-tail contribution. Its comparison to our exhaustive far-only error indicates how much a sampled gate can miss. It does not define a guaranteed field error or a promised bound for every list. [Raw-field and operator scorer](score.py)

| Basis and builder | Lists exceeding 1e−11 in either norm, of 53 | Worst accumulated far error, either scaling/channel | TE / TM discrepancy from same-mesh Dense |
|---|---:|---:|---|
| P2 shipping | 0 | 2.49e−12 | 6.08e−11 / 5.15e−11 |
| P2 nested | 1 | 2.55e−8 | 9.27e−7 / 1.62e−6 |
| P2 nested with list 9 replaced | Selected list uses exact coefficients | — | 1.49e−10 / 1.23e−10 |
| P3 shipping | 0 | 2.37e−12 | 1.37e−10 / 3.05e−11 |
| P3 nested | 1 | 6.98e−8 | 8.53e−7 / 1.85e−6 |
| P3 nested with list 9 replaced | Selected list uses exact coefficients | — | 2.43e−10 / 7.32e−11 |

The affected leaf is cluster 9 on both rungs. It has 110 rows and 438 partner columns at P2, and 164 rows and 656 partner columns at P3. Its worst final physical row error was 6.62e−8 of the operator norm. Its dimensionless error was 6.98e−8. The candidate's maximum dimensionless **sampled** error on P3 was only 1.24e−12. In the intervention we kept the nested decision everywhere else and replaced the identified list for both channels with direct oracle entries. We rebuilt operator indices and norms, ran the original sample gate, then used the original solve and certification. This was a post-hoc cause test that benefited from exhaustive knowledge. Its verification and storage costs do not imply a generally cheap repair. [Intervention source](substitute.py)

The location of the worst equation is informative. On the fine mesh it is tree row 653, physical degree of freedom 4,357, an interior basis node on the air–dielectric interface of the detached bar. It lies about 0.40 mm from the bar's rear corner and about 50 mm from the nearest junction. Other high-error rows also occur on the coated conductor. These locations establish where the construction failed on this geometry. Ascribing the errors to the 0.5 mm gap or simply using a junction-distance cutoff would go beyond these observations. [Physical-row and exact Dense checks](../oracle/REVIEW.md)

## Would checking more entries catch it?

The separate detector trial fixed its rules on other evidence. We measured every row against 8 or 32 evenly spaced columns of **every** partner list, for both channels. The raw partial row sum is a lower bound for that list's physical row error. Multiplying the sum by the width-to-sample-count ratio is an empirical estimate. At both orders, the 8-column lower bound found only list 9. At P3 the extrapolated version also flagged sound list 58. The 32-column checks found only list 9 on both rungs. Eight columns added 73,520 and 110,184 logical coefficient positions respectively, below 1% of each shipping operator's construction count. On a fixed P1 input these same rules missed a genuinely bad list even at 32 columns. Neither their cost in logical entries nor their performance on the one large discrepancy supplies a universal detector. [Independent probe protocol and cross-analysis](../policy/REVIEW.md)

## Actual physical accuracy

All four jobs published under shipping Standard. Against Claude's spatially refined Dense P3, published shipping TE/TM differed by 1.01495e−5 / 9.48537e−6, nested by 9.99783e−6 / 9.44687e−6, and the corrected control by 1.01494e−5 / 9.48531e−6. The additional Nyström field agrees with the native reference but was produced below that prototype's normal guard threshold. We used it as a diagnostic reference. The closeness of the nested result to a refined physical reference includes mesh error and cannot excuse its large matrix defect. The shipping result on one thread reproduced the prior four-thread field bit-for-bit. The archived experiment's “within 1e−5” description is slightly too strong for shipping TE.

The large enough P2/P3 sampling errors caused measurable field changes despite small reported solve residuals. On this fixture those changes remained well below the actual mesh discrepancy. This evidence rules out shipping the candidate and explains the previous same-mesh discrepancy. Linux only. No Windows or physical 32 GB desktop measurements.

## Reproduction

Use the release Python environment with GRIM_ROOT and SPARSE set as in the root guide. Run the first batch before the substitution, since it uses the list identifiers determined by the independently measured audit. The initial complete runs include deliberate verification and are unsuitable for estimating production wall time. From this folder:

```bash
taskset -c "$BENCH_CPU" bash series.sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NESTED_G_ANC=256 NESTED_DELTA=0.05 taskset -c "$BENCH_CPU" "$PYTHON" run.py nested substitute substitute
"$PYTHON" score.py
```
