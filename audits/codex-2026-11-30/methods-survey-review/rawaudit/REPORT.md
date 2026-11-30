# Independent reconstruction of the methods-survey measurements

The numerical records for the four cases reproduce. Across all 36 jobs, 30 had valid finite complex TE and TM fields at all 180 sampled directions. Six recorded refusals. Reading the arrays independently reproduced every archived error and all 24 pair/channel measurements exactly in binary64. Four fresh processes also reran the (6,6) Nyström jobs from Claude’s unmodified solver. The largest change from the archived fields was 3.04e−14 of peak. [All 36 jobs, costs and errors](results/JOB_TABLE.md) · [Raw rescore and ratio calculations](results/rescore.json) · [Fresh jobs](results/fresh_jobs.json)

## Four cases with the original self-references

| Body, frequency | (6,6) worst-channel error | First tested non-reference field below 1e−6 in both channels | Claude job wall |
|---|---:|---|---:|
| Notch, 3 GHz | 6.354e−5 | (8,12), 3.749e−7 | 3.98 s |
| Twin, 4.4 GHz | 5.751e−5 | (12,16), 2.038e−7 | 59.58 s |
| Notch, 15 GHz | 1.939e−5 | (8,12), 1.146e−7 | 6.35 s |
| Twin, 15 GHz | 9.403e−5 | No qualifying field before the (16,20) self-reference | (12,16) took 76.91 s and had 2.293e−6 error |

“1e−6 to 1e−7 in four to six seconds on three of four cases” needs a numerical tolerance attached. Two cases reached ≤1e−6 on that approximate budget. The third was 4.922e−6 at 4.57 s and still 3.351e−6 at 10.15 s. The low-frequency refined Galerkin and finest Nyström fields differ by 2.44e−8 TE and 2.56e−8 TM on the notch, and 8.11e−7 TE and 8.31e−8 TM on the twin. Fine-reference disagreement limits interpretation of the smallest quoted digits. The external 15 GHz Galerkin references are a separate experiment.

The “shipping” S rows use the production Automatic algorithm with a custom six-limit 1e−3 or 1e−4 policy. B uses a research P2/P3 route. The fixed Nyström rows return any finite solve that does not raise. Neither an extinction check nor a mesh check controls publication in that driver. Costs in the table belong to those jobs. Selecting the most accurate affordable (order,depth) after examining reference fields provides no production selection rule.

## Cross-method and pair comparisons

| 4.4 GHz twin | TE difference | TE Galerkin error | TM difference | TM Galerkin error |
|---|---:|---:|---:|---:|
| Galerkin P2/P3 versus Nyström (6,6) | 1.33077e−3 | 1.27346e−3 | 1.58948e−5 | 2.07506e−5 |
| Refined-P2 versus Nyström (6,6) | 1.14480e−3 | 1.08747e−3 | 2.26631e−5 | 2.75197e−5 |

Nyström (6,6) has TE/TM errors 5.75055e−5 and 5.05614e−6 on that input. Both comparisons would expose the global 1e−3 failure because of TE. Both understate Galerkin error in TM on the very same input. This rules out interpreting the difference as a bound for each polarization. An additional search over all original saved Galerkin/Nyström combinations found no threshold in these four case archives where the maximum difference across **both** channels was smaller than the errors of both fields.

Simultaneously changing order and depth gave a maximum fine-error/change of 0.435647 in 16 channel measurements from eight mesh transitions on four related cases. Holding order at 8 and raising depth from 8 to 12 on twin at 15 GHz produced TE change 3.4143e−7 and error 7.2049e−5, a ratio of 211.02. Eight successful mesh transitions are insufficient to certify a fine error on another geometry. [All pairs](results/rescore.json)

## First-mode repair and physical checks

I rebuilt the 0.10 × 0.06 m rectangle at the archived frequency 2.9134590017257165 GHz, using 180 incidences, both channels and three independent P3 Galerkin meshes. The additional (14 divisions per wavelength, 15 corner layers) reference had 2.20e−8 TE / 1.69e−9 TM spread from the previously finest P3 field. Unaugmented TE erred by 1.7101 times peak. The next representable binary64 frequency gave 1.8941. Interior rows reduced TE error to 1.050e−7. Combined-field TM gave 8.66e−8 with condition 21.34. Plain TM was accurate to 8.92e−8 despite condition 1.29e12 and interior residual 3.29. A large residual or poor condition can coexist with an accurate far-field observable. The indirect TM CFIE does not have a physical extinction identity for its interior continuation. [Exact-mode fields and measurements](results/mode.json)

The data field called condition for augmented TE is computed on the square boundary matrix before the interior rows are appended. At the exact rectangle mode this returned 6.01e14; direct SVD of the rectangular matrix actually solved gave 7.13. Also the interior-row count is eight per edge, hence 32 for the rectangle, 40 for Claude’s notch and 64 for the twin. Rows reporting extinction after the TE least-squares solve evaluate the fitted rows, while the independent extinction survey in nystrom_pec.py uses the plain boundary-only solve. Those residuals have different meanings.

I recomputed shipping bistatic fields for twin at 4.4 GHz at 14 and 20 points per wavelength. TE peak field error rose from 0.011714 to 0.037326, and maximum energy defect rose from 0.0046172 to 0.0107654. TM error at 20 ppw was 1.56706e−4 with energy defect 2.62884e−6 and reciprocity defect 3.18988e−6. Across all archived cases the error/energy ratio spanned 0.772–568.70 and error/reciprocity 2.912–308.73. The optical theorem is being applied to lossless bodies. This table uses 36 incidence angles with 360 observation angles per incidence. Its error numerator is taken along 36 monostatic entries and normalized by the peak of the 180-angle reference; the report’s general 180-angle metric does not apply to this experiment. [Replayed 36-by-360 fields and metrics](results/cert.json)

## Trefftz and its amplitude convention

The archived TM held-out residual exceeded the field error by factors 11.98–53.62 on ten runs across two bodies. A fresh 30-sources-per-corner fit produced TE errors 0.22660 on the notch and 0.070685 on the twin. TM errors were 1.3893e−4 and 1.0619e−6. The poor TE conclusion for the tested polygonal source layout reproduces. A factor between a weighted boundary residual and a far field also depends on stability of the scattering problem. These ten TM results do not establish a conservative universal multiplier. [Polygon fits](results/trefftz.json)

The report describes fitting the conversion −4i on one notch. I separately fed Claude’s outgoing-source basis, analytic normal derivatives and angular radiation evaluator into collocation at 240 physical points on a translated, genuinely circular 17 mm PEC. I used 90 off-surface monopoles and compared every complex value to GHOST’s closed-form cylindrical-wave series with the known translation phase. Both TE and TM across 180 incidences at 2, 9 and 15 GHz agreed to ≤4.99e−14 of peak with the fixed −4i. No scale or phase was fitted. This checks the convention and smooth-boundary evaluation directly. It does not repair the source convergence on polygon corners. [Analytic checks](results/normalization.json)

## Reproduction

The scripts use Claude’s 0914b0a tree for implementations and prior references, and production 0ebf027 for the fresh Galerkin comparisons. Set paths to the two exports and run in this directory.

```sh
export CLAUDE_ROOT=/path/to/0914b0a GRIM_ROOT=/path/to/0ebf027
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python rescore.py
python replay_jobs.py
python fresh_controls.py mode
python fresh_controls.py cert
python fresh_controls.py trefftz
python normalization.py
```

All fresh runs used Linux and one numerical thread. Other experiments shared CPU during the replays. Use the fresh runs for field reproducibility, and the original job table for Claude’s timing observations. New Windows and physical 32 GB desktop runs were outside this test.
