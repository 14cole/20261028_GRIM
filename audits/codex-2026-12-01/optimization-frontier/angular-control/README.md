# Independent Dense and Automatic control for incident-wave phase factoring

A single asymmetric penetrable body has three lobes, an aspect ratio below one, a rotation of 0.58 radians, and lossy electric and magnetic response (relative permittivity 2.6−0.12i and permeability 1.12−0.02i). The 2.45 GHz solves cover 241 slightly unevenly spaced monostatic angles from approximately −87.5° to 102.5°, with both polarizations. I built inputs at the origin and translated by (13.25, −27.5) m. Each run started a new Python process on shared Linux with the compiled kernel and one CPU thread.

| Complete configured Dense job | Panels published | Maximum moved candidate vs same-coordinate stock, TE / TM | Worst discrepancy from the two-way translation law, either implementation | Quality outcome |
| --- | ---: | ---: | ---: | --- |
| Specified P1 | 2,304 | 3.58e−13 / 4.00e−13 | 6.68e−13 | All passed |
| Shipping Automatic/Standard | 432 | 3.41e−13 / 4.10e−13 | 6.66e−13 | All certified |

The metric is the maximum absolute difference between the stored complex fields divided by the maximum stock amplitude in each channel. The translation-law comparison first multiplies each complex field at the origin by exp(2ik d·s). All jobs retained 241 right-hand sides in the direct Dense route and showed no reduction in column count. No speed comparison is supported by these single trials. These tests check physical phase, both paths' published fields, and the production quality outcome. They do not measure absolute discretization error.

## Empty-input correction

The original candidate indexed the first mesh element even when there were none. Direct calls to incident_loads on a real, empty LinearMesh returned two zero arrays on stock and raised IndexError on the original candidate. The public mesh constructors in twod/geometry.py reject empty input before a configured solve reaches the kernel. A valid all-false mask, invalid mask size, and the cases using supplied output buffers preserve stock behavior.

The research patch centered-incident-empty-safe.patch applies to main at 3087561. It skips forming the common phase for an empty selection. It preserves coefficient validation, cache invalidation and ownership, and supplied accumulation buffers. All four regression tests pass on stock and on the corrected patch. The original candidate fails two tests. The two translated complete jobs were rerun against the corrected patch; every raw field and angle matched the original candidate bit for bit in both Dense and Automatic.

From a clean checkout of 3087561 run `bash run.sh /absolute/path/to/checkout` from this directory. The runner creates two temporary research source trees. The historical candidate is retained in centered-incident-original.patch. Numerical comparisons and raw arrays are under results/. Wall and peak RSS records are reported per trial for reproducibility. Windows and a physical 32 GB desktop were untested.
