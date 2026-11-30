# Independent tests of geometric corner grading at interfaces

We tested three asymmetric, literal 2-D polygon scenes at 3 GHz. A PEC core partly covered by a dielectric has two physical junctions where a TYPE 2 bare arc, TYPE 3 dielectric/air arc and TYPE 4 covered core meet. A second four-edged PEC core carries a uniform 25 µm coating formed by exact parallel offsets of all four edges. The third fixture has two disjoint PEC bodies whose facing straight sides are 240 µm apart and whose tips are offset along those sides. Coatings use εr = 2.8 − 0.08i, μr = 1.05 − 0.015i. All accepted runs used the shipping full boundary equations and returned both TE and TM for all 180 angles. No thin-layer approximation was active.

The preregistration preceded opening any of Claude's evidence. Experiment code and inputs were developed independently. The first header-label pilot used a trailing number, which GHOST read as a segment-type declaration. We corrected the labels before collecting numerical results. Exact inputs are in geometries/. An additional projected-tip spacing control was added after identifying a regression on the PEC gap.

For each edge, the candidate puts relative widths q², q, 1, …, 1, q, q² across the nominal panel budget. We used q = 0.50 and 0.22, so successively smaller panels end at a geometric vertex. The rule assigns identical nominal counts to all physical edges, and intentionally does not presuppose a close-boundary or wavelength safeguard. Uniform controls specify a native panel count on each literal edge. GHOST can add panels for corner protection and grading balance, giving different realized unknown counts. Repeated timing comparisons use new processes with one numerical thread pinned to CPU 2. Elapsed time covers reading the literal input through writing the raw fields; importing GHOST precedes the timer. Peak RSS includes imports. The single-mesh checked calculations exclude any Automatic refinement ladder.

## Accuracy and conditioning

The table gives the maximum absolute complex-field discrepancy across 180 angles, normalized by the channel's reference peak. Primary references are independent uniform P3 meshes with 80 nominal panels per physical edge. The P3 48→80 refinement and a uniform P2 cross-check differed by at most 6.27e−6 on the junction, 3.68e−5 on the coating and 4.52e−6 on the gap, including both polarizations. For the junction, the independent P2 mesh had 48 nominal panels per edge, and 80 for the thin and gap cases. These values are field-level reference sensitivity. Differences below this scale should be interpreted as agreement with particular numerical meshes.

| Fixture, P3 with 12 requested panels/edge | Uniform TE / TM | Mild TE / TM | Strong TE / TM | Estimated condition, uniform / mild / strong |
|---|---:|---:|---:|---:|
| Partial-coating junction | 2.96e−5 / 2.43e−5 | 2.70e−6 / 3.59e−6 | 8.65e−7 / 5.63e−7 | 16,991 / 89,049 / 673,395 |
| 25 µm coating | 3.93e−4 / 4.68e−5 | 6.51e−5 / 1.02e−5 | 4.11e−5 / 1.31e−5 | 5,649 / 6,125 / 10,744 |
| 240 µm gap | 2.39e−4 / 1.52e−5 | 2.85e−4 / 2.02e−6 | 3.22e−4 / 2.34e−7 | 42,153 / 45,122 / 50,660 |

The uniform junction was already within 1e−4 at six requested panels per edge. At twelve, stronger grading bought little resolvable absolute accuracy and raised the condition estimate by 40×. For the 25 µm coating the mild graded mesh had a minimum realized panel length of 225 µm (nine times the thickness). Uniform and mild had exactly 519 unknowns per polarization. Grading turned failure at 1e−4 into agreement below 1e−4 against all three reference meshes. On the strong mesh GHOST introduced a panel as short as 20.1 µm and used 582 unknowns; within reference uncertainty its fields have no demonstrated advantage over mild.

For the near-touching bodies, spending more of a fixed budget at corners worsened TE. At six requested panels per edge the TE discrepancy was 2.91e−4 uniformly, 4.27e−4 with mild grading and 1.21e−3 with strong grading. TM improved from 3.85e−5 to 3.29e−6. The strong mesh breached even the secondary 1e−3 target while the uniform mesh met it. The algebraic gates passed. This makes checking both polarizations and resolving interactions across a gap necessary even with well-graded corners.

The physical 4-panels-per-material-wavelength floor rejected three coarse graded inputs before assembly. With only six nominal panels, the long middle portion of an edge breached that floor in the strongly graded junction and in the mild and strongly graded coating. Compliant native inputs at twelve panels per edge then solved successfully. Turning off that floor was not tested.

## Local powers at the material junction

For a PEC core, the static leading field near a junction is proportional to r^λ within each sector. If α is the air sector, β the coating sector, and a the coating's relative principal coefficient, the TM characteristic is cos(λα) sin(λβ) + a sin(λα) cos(λβ) = 0 with a = 1/μr. For Neumann TE it is sin(λα) cos(λβ) + a cos(λα) sin(λβ) = 0 with a = 1/εr. Both follow from continuity of the field and weighted angular derivative and the homogeneous PEC condition. The smallest nonzero roots continued from the lossless problem at the two physical junctions are TE 0.815−0.00268i and 0.761−0.00256i, TM 0.700+0.00159i and 0.662+0.00127i. Geometry alone does not give the two material-dependent powers. These are local trace powers; a field-error budget needs an independent whole-field comparison.

## Compression and cross-gap spacing

Shipping Compressed used a genuine hierarchical operator in the larger 3 GHz cases. At the same nominal 40 panels per edge the shipping mesh planner introduced a different number of vertices on graded inputs. To isolate that effect, a further uniform run used 43 per edge on coated and near-gap cases and closely matched the graded unknown count. Each large operator figure below comes from one fresh process. Time includes all 180 directions in both polarizations. Queries are the first polarization's reported requested-coefficient fraction. Ranks are the reported maxima for the two operators, in native evaluation order.

| Geometry and mesh | Unknowns/pol | Seconds | Peak MiB | Coefficient fraction | Maximum ranks | Dense / total interaction lists |
|---|---:|---:|---:|---:|---:|---:|
| 25 µm coat, uniform 40 | 1,527 | 14.93 | 185.3 | .788 | 36 / 33 | 6 / 15 |
| 25 µm coat, uniform 43 | 1,635 | 14.74 | 194 | .764 | 36 / 34 | 8 / 15 |
| 25 µm coat, strong 40 | 1,626 | 15.21 | 200.5 | .753 | 38 / 36 | 8 / 15 |
| 240 µm gap, uniform 40 | 1,341 | 8.97 | 167.0 | .668 | 16 / 17 | 0 / 18 |
| 240 µm gap, uniform 43 | 1,434 | 8.49 | 171.9 | .650 | 16 / 16 | 0 / 19 |
| 240 µm gap, strong 40 | 1,449 | 12.63 | 182.0 | .683 | 16 / 15 | 0 / 19 |

Rank, cluster geometry, near interactions and the resulting runtime did not move together. On the gap, compression was slower and consumed more RAM on the graded mesh even though maximum rank changed by at most one. On the explicit thin coat the coefficient fraction slightly decreased at closely matched dimensions, but the maximum rank rose. This comparison covers small matrices relative to the desktop limit, and the large-route timings have one replicate per configuration. Raw operator and inverse diagnostics are archived verbatim.

At 40 nominal panels per edge on the partial coating, the uniform Compressed solve succeeded (1,684 unknowns, 9.35 s / 171.6 MiB). Strong grading was rejected by shipping's real condition gate at 7.55e6 versus its 1e6 threshold. The qualification decision remains a failure even if a diagnostic run can return fields. A matched unknown count was unnecessary for this threshold counterexample.

A targeted diagnostic on the 3 GHz gap shifted one existing knot on each facing straight edge, lining it up with the other edge's projected endpoint. The contour, total number of submitted primitives and nominal polynomial order were preserved. With strong grading at six requested panels per edge, TE discrepancy fell from 1.21e−3 to 5.76e−5. At twelve the change was 3.22e−4 to 5.06e−5. The three reference meshes agreed on the pass/fail reversal for the coarser case. This demonstrates an interaction with the opposite edge's geometry. It supports testing a projected-endpoint or close-face spacing rule before allowing deep corner refinement on separated objects. It does not identify a universal gap tolerance.

## Higher electrical size and independent checks

At 15 GHz the unchanged two-body gap fixture spans about 5.3 free-space wavelengths. A separate set of six P3 candidates used 24 or 40 nominal panels per edge, with enough sampling along the long sides for the shipping wavelength gate. Uniform P3 meshes with 48, 80 and 112 panels per edge and uniform P2 at 80 supplied reference checks. The 112-panel-per-edge P3 reference had 1,163 realized panels, 3,489 unknowns and a peak process memory of 750 MiB. Its maximum field discrepancy from P3 at 80 was 1.27e−5 TE / 2.25e−6 TM, and from P2 at 80 was 6.03e−5 / 7.03e−6. The absolute field values have no analytic error bound, and these reference variations limit claims about small differences.

| 15 GHz PEC gap | Uniform TE / TM | Mild TE / TM | Strong TE / TM |
|---|---:|---:|---:|
| 24 panels/edge | 3.17e−4 / 1.69e−5 | 2.02e−4 / 1.50e−6 | 1.63e−4 / 1.08e−6 |
| 40 panels/edge | 6.94e−5 / 7.82e−6 | 5.62e−6 / 5.00e−7 | 1.40e−5 / 1.32e−6 |

All 24-panel cases missed the 1e−4 target and all 40-panel cases met it against each independent reference. In the finer set the uniform/mild/strong runs needed respectively 4.88/5.91/6.26 s and 202/207/212 MiB. The graded 40-panel set delivered good field comparisons; the uniform case already achieved the target fastest. The adverse effect at 3 GHz on the coarser distribution is therefore conditional on mesh and frequency, and the result at 15 GHz supplies no unconditional recommendation to grade or to turn it off around a gap.

For the 3 GHz partial-coating gate failure we also captured non-publishable diagnostics from Dense and Compressed at 1,777 unknowns on the identical strongly graded mesh. Both backends reported a failed quality gate. Their fields agreed with the uniform reference to 1.38e−6 TE / 9.12e−7 TM for these illuminations. A fortuitously good field on a single geometry does not establish conditioning or justify weakening the shipping gate. The evidence folder failed_gate_diagnostic/ is separate from the accepted runs. Actual same-mesh Dense/Compressed field discrepancies for the strongly graded gap and thin-coating cases are in extra.json.

## Decision and reproduction

Keep selective corner grading as an experimental mesh amendment for strict field accuracy. Use an interior wavelength bound and preserve sampling of the opposing surface at close approaches; test all requested physical channels and ship only outputs passing the usual numerical gates. A one-size rule that moves points from the interacting faces to every vertex is inappropriate for these fixtures. The controls measure one Linux host, one CPU thread, and matrices far smaller than a full desktop limit. The comparison does not establish a platform-wide speed or RAM factor.

With CHECKOUT pointing to GHOST main at 0ebf02758a37f65237cc5fbadea7dda5f31b1892, run from this directory. The input generator and numerical runner only write beneath the experiment directory. Choose an available CPU via the CPU environment variable; the original was CPU 2.

```sh
bash suite.sh "$CHECKOUT"
bash extended.sh "$CHECKOUT"
bash aligned.sh "$CHECKOUT"
bash matched_size.sh "$CHECKOUT"
bash higher_frequency.sh "$CHECKOUT"
bash diagnostics.sh "$CHECKOUT"
python local_exponents.py
python summarize.py
python summarize_extra.py
```

The submitted geometry files are in geometries/. Every successful fresh process saved both unmodified 180-angle complex field arrays and each channel's per-angle residual array. All settled processes saved JSON with wall time, peak RSS, strict gate result, and either full native metadata or the exact rejection. summary.json and extra.json reconstruct field comparisons from those files. The matched-size pilot initially attempted to estimate a junction count from a rejected run that had no published unknown count. The script now limits that interpolation to the two cases that produced qualified fields. There was no independent Windows or physical 32 GB desktop measurement.
