# Off-boundary equations at fictitious resonances

Adding 27 equations from independent evaluations of the fields away from the boundaries repaired the tested false resonances in both polarizations. On a square PEC core with a vacuum shell, the largest TE complex-field discrepancy at the core's first diagonal mode fell from 197% to 0.0263%. At the rectangular outer contour’s own mode, a separate circular PEC control fell from 667% TE and 1,048% TM to 0.0763% and 0.0870% against analytic fields. At neighboring frequencies the errors were already comparable to discretization error. This is a candidate stabilization for the direct-trace research formulation.

## Construction

For each polarization we assembled the existing Nyström square trace system unchanged. We appended two kinds of Green-representation identities, following the CHIEF principle of enforcing independent equations away from the mesh. Inside the outer contour, the outer air layer potential S₀ q − D₀ u must equal the incident plane wave. In the core and outside the coating the shell’s continuation must vanish. Its expression is the outer shell potential S₁ βq − D₁ u minus the corresponding core potential S₁ qᶜ − D₁ uᶜ. Here β is εr for TE and μr for TM. Both contour normals point out of their enclosed region. The derivatives stored as coefficients are divided by the free-space wavenumber. Every added row converts them back to physical derivatives. All right-hand sides use the existing phase convention.

We placed eight asymmetric points inside the core, six in the coating and five outside the outer interface. The air identity at the 14 interior points and shell identity at the 13 core/exterior points yielded 27 rows. Winding tests classified every point on its literal polygon and segment-distance tests kept every point at least 2.2 mm from any interface. A 27-point Gauss rule integrated the interpolated traces along each source panel. A disjoint set of 17 core, 13 coating and 11 exterior probes used a 41-point rule for validation. We retained the original square equations with unit weight, normalized the columns of the augmented matrix, and used complex pivoted QR for all 180 angular right-hand sides. Independent checks also reevaluated all three boundary equations at displaced target nodes on every panel. Probe coordinates and distances accompany this report.

## Independent fields

The square results below use independent public GHOST degree-two reference solves. Vacuum references remove the fictitious outer interface entirely. The lossless shell has εr=2.25 and μr=1. The circular control uses exact PEC partial waves, with a 96-sided core for the trial and an off-center rectangular vacuum interface. Error is the maximum absolute complex discrepancy across angles divided by the maximum reference amplitude for that polarization. Square core frequencies are ratios of the first diagonal interior mode. The rectangular outer frequency is 2.2403937 GHz.

| Geometry and frequency | Reference | Ordinary TE / TM | Augmented TE / TM |
|---|---|---:|---:|
| Vacuum square core, exact mode, 4.2397056 GHz | GHOST 96-subdivision | 197% / 0.0233% | 0.0263% / 0.0233% |
| Same, at 0.9999 times mode | GHOST 96-subdivision | 0.0372% / 0.0233% | 0.0263% / 0.0232% |
| Same, at 1.0001 times mode | GHOST 96-subdivision | 0.0251% / 0.0233% | 0.0263% / 0.0233% |
| Lossless dielectric square, exact core mode | GHOST 48-subdivision | 167% / 0.0289% | 0.0284% / 0.0289% |
| Vacuum square core, exact rectangular outer mode | GHOST 64-subdivision | 231% / 272% | 0.0240% / 0.0175% |
| Vacuum, circular core, exact rectangular outer mode | Analytic circle | 667% / 1,048% | 0.0763% / 0.0870% |
| Circular control, 0.98 times outer mode | Analytic circle | 0.0689% / 0.0854% | 0.0689% / 0.0854% |
| Circular control, 1.02 times outer mode | Analytic circle | 0.0840% / 0.0886% | 0.0839% / 0.0886% |

At the exact square-core frequency the ordinary TE column-normalized two-norm condition number was 4.42e8. Augmentation reduced it to 75.4. The withheld shell identity mismatch fell from 4.72 to 1.90e−5 incident-wave amplitudes. For TM the far fields were already close while the ordinary shell identity mismatch was 510. Augmentation cut it to 1.04e−5. At the exact circular-control frequency the ordinary shell test alone was only 3.9e−6 TE and 4.8e−6 TM even while the fields were grossly wrong. Its withheld **air** identity mismatch was 8.12 TE and 9.97 TM. The augmented solve reduced these to at most 2.58e−6. Its condition numbers fell from 6.83e9 / 8.57e9 to 135 / 356.

The square-core TE error under augmentation decreased from 0.412% to 0.166%, 0.0667% and 0.0273% at successive corner refinement depths 1–4 against the same 64-subdivision reference. The separate 96-subdivision reference gives the quoted 0.0263% finest error. Weak loss (εr=2.25−0.0225i) suppressed the large discrepancy on this fixture, and ±2% tests of both square setups showed little change in field accuracy from augmentation.

## Failure and cost

Using only the air identity, only shell constraints outside the entire body, or both sets restricted away from the core left the exact square-core TE error at roughly 200–249%. Multiplying the full added equations by 0.1, 1 or 10 gave comparable far fields, with different backward residuals. At unit weighting the repaired depth-four square TE residual on the original square equations was 8.56e−7, up from 3.52e−15. The two independent sets of equations agree up to the error of the finite discretization, so a physically improved least-squares solution need not solve either discretization to roundoff. The independent displaced-node boundary equations still showed local discrepancies of about 0.00146 TE and 0.00396 TM at this resolution.

Two observations matter for automatic switching. At depth one the ordinary TE condition number after column normalization was 6.79e5, below a hypothetical 1e6 threshold, while the field error was 137% and the ordinary collocation residual was 2.32e−15. Also, at the circular control a test limited to the shell identity would have missed large errors. This two-norm condition number belongs to a different discrete formulation from production GHOST. Its threshold should not be transferred directly. Finite probe locations can also land at mode nodes or undersample higher-frequency fields. This experiment does not establish a universal selection rule or production acceptance thresholds.

For a depth-four square system, 27 additional rows enlarged a 480-column coefficient matrix by 207,360 bytes, or 5.6% of its entries. Across 24 matched matrix/polarization/frequency cases on one CPU thread, median factor-and-solve time was 0.026 s for LU and 0.125 s for augmented QR including 0.055 s to construct its added rows. Building the common boundary operators took about 0.285 s per frequency. These stage timings exclude diagnostic SVDs, separate held-out assembly and residual checks. Neither peak process RAM nor speed against the complete production workflow was measured. Additional geometric categories, independent placements, higher modes, more than one core and acceptance criteria for the overdetermined equations remain open.

## Reproduction

The experiment uses only research modules and inputs beside this folder. From guard/ use the same NumPy/SciPy environment. The resonance/results/ folder supplies the independent polygon and exact-circle reference arrays named in each output row. Each run requires a fresh output folder.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python experiment.py rerun
python experiment.py rerun-extra --extra
python verify.py rerun rerun-extra
```

results/ contains the square core and rectangular outer comparisons, offset frequencies, mesh sequence and missing-probe/weight controls. extra/ contains the tighter frequency offsets and finer references plus the independent circular control. fields.npz retains the complex angular arrays for each trial. rows.jsonl records the reference filename, time breakdown, condition, independent probe/boundary errors and true-field error. All 106 archived complex-field discrepancies were recomputed from their source reference arrays exactly. Small LU variations in the severely ill-conditioned controls caused up to 1.37e−7 relative field variation against the earlier separately batched trials. No production code was changed.
