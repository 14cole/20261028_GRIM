# Change due to extrapolation alone

Use the exact [sphere controls and timing records](ELECTRICAL.md). Rebuild a separate FULL_WAVE archive for each run from its complex field, direct difference and scale. Reopen it with `fullwave.review` using `--correction`. Check every real and imaginary part in the exported CSV against the two original arrays. The following tests use the series for diagnosis only. Each decision in the solver uses its own two grids.

Direct counts local flags on the fine and coarse fields. Correction compares the returned field with the direct fine field. Count relative complex changes greater than the equivalent of 1 dB in band and 3 dB below it. Ignore changes for which both amplitudes are more than 80 dB down. Use the fine peak, and classify a sample in band by the stronger direct field for the first check and by the fine field for the second. Extra marks a correction flag without a direct flag. Count extras where the final magnitude actually missed the exact value by over 1 or 3 dB. Exclude exact nulls from dB error counts. Quiet counts errors above 3 dB missed by the direct condition alone or by the union of both tests.

| Input | Samples | Direct | Correction | Extra | Extra >1 | Extra >3 | All >3 | Quiet direct | Quiet both |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| electric 0 | 672 | 35 | 92 | 58 | 0 | 0 | 0 | 0 | 0 |
| magnetic 0 | 672 | 60 | 99 | 39 | 1 | 0 | 0 | 0 | 0 |
| dense 0 | 672 | 397 | 542 | 145 | 0 | 0 | 9 | 0 | 0 |
| loss 0 | 672 | 134 | 465 | 331 | 0 | 0 | 0 | 0 | 0 |
| mixed 0 | 672 | 20 | 27 | 13 | 0 | 0 | 0 | 0 | 0 |
| electric 12 | 672 | 35 | 92 | 58 | 0 | 0 | 0 | 0 | 0 |
| magnetic 12 | 672 | 53 | 82 | 29 | 0 | 0 | 0 | 0 | 0 |
| dense 12 | 672 | 254 | 427 | 173 | 0 | 0 | 5 | 0 | 0 |
| loss 12 | 672 | 57 | 224 | 167 | 0 | 0 | 0 | 0 | 0 |
| mixed 12 | 672 | 20 | 27 | 13 | 0 | 0 | 0 | 0 | 0 |
| electric 16 | 672 | 28 | 36 | 8 | 0 | 0 | 0 | 0 | 0 |
| magnetic 16 | 672 | 32 | 48 | 16 | 0 | 0 | 0 | 0 | 0 |
| dense 16 | 672 | 127 | 271 | 144 | 0 | 0 | 3 | 0 | 0 |
| loss 16 | 672 | 33 | 44 | 11 | 0 | 0 | 0 | 0 | 0 |
| mixed 16 | 672 | 17 | 13 | 4 | 0 | 0 | 0 | 0 | 0 |
| electric 20 | 672 | 28 | 26 | 0 | 0 | 0 | 0 | 0 | 0 |
| magnetic 20 | 672 | 28 | 31 | 3 | 0 | 0 | 0 | 0 | 0 |
| dense 20 | 672 | 90 | 169 | 79 | 1 | 0 | 3 | 0 | 0 |
| loss 20 | 672 | 30 | 34 | 4 | 0 | 0 | 0 | 0 | 0 |
| mixed 20 | 672 | 9 | 3 | 2 | 0 | 0 | 0 | 0 | 0 |
| **electrical_cells** | 13440 | 1487 | 2752 | 1297 | 2 | 0 | 20 | 0 | 0 |
| dense 24 | 672 | 75 | 108 | 33 | 0 | 0 | 0 | 0 | 0 |
| magnetic 24 | 672 | 28 | 22 | 0 | 0 | 0 | 0 | 0 | 0 |
| electric 24 | 672 | 28 | 23 | 0 | 0 | 0 | 0 | 0 | 0 |
| mixed 24 | 672 | 6 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| loss 24 | 672 | 28 | 31 | 3 | 0 | 0 | 0 | 0 | 0 |
| **electrical_finer** | 3360 | 165 | 185 | 37 | 0 | 0 | 0 | 0 | 0 |
| electric release | 672 | 28 | 23 | 0 | 0 | 0 | 0 | 0 | 0 |
| magnetic release | 672 | 28 | 22 | 0 | 0 | 0 | 0 | 0 | 0 |
| dense release | 672 | 75 | 108 | 33 | 0 | 0 | 0 | 0 | 0 |
| loss release | 672 | 28 | 31 | 3 | 0 | 0 | 0 | 0 | 0 |
| mixed release | 672 | 6 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| lossy_pair release | 672 | 26 | 25 | 0 | 0 | 0 | 0 | 0 | 0 |
| low_loss release | 672 | 45 | 111 | 66 | 0 | 0 | 0 | 0 | 0 |
| magnetic_high release | 672 | 36 | 45 | 13 | 0 | 0 | 0 | 0 | 0 |
| higher release | 672 | 28 | 28 | 0 | 0 | 0 | 0 | 0 | 0 |
| faint release | 672 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **electrical_release** | 6720 | 300 | 394 | 116 | 0 | 0 | 0 | 0 | 0 |

Review the size and phase of the correction separately. Large extrapolation changes can improve a weak answer, so their presence does not establish an accuracy failure. The direct-grid flags, large-correction rejection and any warnings specific to either participating grid are still relevant.

## Repeat in tools/FULL_WAVE

Regenerate the inputs with [ELECTRICAL](ELECTRICAL.md).

~~~sh
python -m checks.extrapolation_review --release
~~~
