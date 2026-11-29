# Independent sharp-slot Nyström checks

The original sharp-slot comparison used GHOST with 1,187 panels as its reference. To assess uncertainty in that reference, the review raised the input subdivision count to 256 and ran a fresh 2,349-panel, 360-angle native Dense GHOST calculation for TM at 4 GHz. It independently read the original slot edges from the geometry file and ran the collocation prototype one level above the original maximum grading depth. All errors below are the maximum complex amplitude difference divided by the reference channel peak.

| Comparison | Relative difference |
| --- | ---: |
| 609 versus 1,187 GHOST panels | 1.30e−5 |
| 1,187 versus 2,349 GHOST panels | 7.11e−6 |
| 756-node Nyström versus 2,349-panel GHOST | 7.14e−6 |
| 864-node Nyström versus 2,349-panel GHOST | 1.93e−6 |
| 972-node Nyström versus 2,349-panel GHOST | 1.59e−7 |
| 864 versus 972 Nyström nodes | 2.06e−6 |

The literal-corner field converges in the tested region. The exceptionally small last cross-method difference is below the last change in either discretization. Treat it as agreement between two particular calculations. The separate manufactured exterior fields test a different boundary excitation, and their analytic comparison is independent of discretization. The original two point sources are inside the conductor and a point in the slot opening is outside, as checked by ray crossing.

A translation by (0.0123 m, −0.0071 m) on each backend tests the complex monostatic phase convention independently of the absolute amplitude. For the 18 tested angles, both GHOST and Nyström accumulated the expected exp(2 i k d·shift), with respective relative differences 5.58e−15 and 1.89e−15. The opposite phase sign produced 1.51 of channel peak. The native cross section also satisfied |B|²/(4k). The circle series, manufactured outgoing wave and literal-geometry checks together support the stated sign and normalization on this scalar formulation.

The polygon and slot timing experiments use the same 360 directions and parser and both compare to a much finer native reference. The equal error band is a tolerance on the maximum complex difference divided by channel peak. The two methods' errors within that band differ. The prototype times assembly, a condition estimate, batched solves, residuals, and raw fields. Its scope is narrower than the production output path, which runs additional checks and forms public result records. Import costs occur before the timing and contribute to peak process memory. Compare the production numerical stages as well as file-to-field elapsed time. These runs cover small closed PEC examples and TM only. Large-scale RAM, TE, dielectric fields and the numerical cost of a full production implementation remain open.

Reproduce from this directory with a GHOST checkout at main `0ebf02758a37f65237cc5fbadea7dda5f31b1892` and the adjacent experiment archive. The output directory must be new.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python check.py "$CHECKOUT" ../alternative repeated-results
```

The recorded run used one CPU (`taskset -c 2`). The original sharp-slot arrays, independent refined fields, translations and all computed discrepancies are sufficient to reproduce the comparisons. See `results/fields.npz` and `results/results.json`.
