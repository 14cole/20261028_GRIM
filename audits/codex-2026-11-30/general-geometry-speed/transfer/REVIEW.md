# Can one receiver teach the solver which interactions to build for the others?

The shipping far-block factors on three dissimilar geometries show that nearby groups of source unknowns can sometimes use a common set of basis functions. The real time opportunity would be to determine those functions before computing all the far interactions. I tried the simplest direct construction as a falsification experiment.

For every repeated source interval in the six native operators, select the first partner in the spatial tree, or the first and last partners. Use those one or two training blocks to choose actual source columns through pivoted interpolation. For every remaining receiver, take just its selected columns and reconstruct its entire far interaction with that source interval. Training receives full blocks from the shipping representation for free in this diagnostic. The withheld receiver contributes none of its entries to the selection. The scoring reference is the existing compressed block, so the errors measure a further approximation to shipping. They are separate from far-field error or the physical discretization.

| Training partners | Withheld blocks | Blocks reconstructed within 1e−8 | Largest relative block discrepancy |
|---|---:|---:|---:|
| One | 436 | 26 | 1.73 |
| Two, with at least three available | 274 | 107 | 0.697 |

With two training partners, the selected columns represented 10–15% of the held-out widths, depending on the geometry and polarization. On the airfoil the worst block discrepancy was 1.24e−7, and on the coated pair it was 0.697. A column fraction alone cannot be turned into a speed estimate. The existing builder also samples coefficients rather than constructing the full uncompressed blocks, and a new builder would pay for its training data and fallbacks.

After this first test, I added a held-out check. It independently evaluates six physical receiver rows and eight previously unused source columns and requires the sampled relative discrepancy to be at most 5e−10. The block target remains 1e−8. Four predetermined draws per eligible block yielded **14 false acceptances in 1,096 trials** for the two-seed rule. These are repeated sampling decisions on 274 blocks. A zero reference norm counts as a refusal. In one case the sampled grid passed on the second polarization of the coated pair although the full block was **1.10e−5** wrong. The one-seed rule also accepted nine bad sampled trials. The archive contains the exact factors for the worst two-seed false acceptance. [Script](check.py) · [Complete block and probe records](results.json)

This result rules out copying a few partners' sample columns as a general assembly shortcut. It leaves a more demanding route open: construct a source basis that accounts for the materially different interactions and verify each remaining block, enriching it or reverting to shipping when needed. That would require demonstrating fewer *actual coefficient evaluations* and faster end-to-end jobs at comparable accuracy. The isolated multiplication speedup alone does not meet either condition.

From this directory, run the following commands using the release Python environment with one BLAS thread. Use the shared subdirectory's capture instructions to regenerate all six original factors. Its bundled raw banks cover four original operators. The witness is self-contained.

```sh
python check.py ../shared/raw --out /tmp/four-operators.json
python check.py witness --manifests witness --out /tmp/worst-block.json
# With a full regenerated set:
python check.py /path/to/all-six-raw --out /tmp/all-operators.json
```
