# What fits before merging the strips

Use actual byte counters from [the 4 GHz correction trials](DEFECT.md) and [the initial 10 GHz impedance sweep](LARGE_SKIN.md). Both use the 100 inch rocket with 100 + 15j Ω surface impedance. The current count and ranks are specific to each run. These are file layout calculations, with no new solve or timing. All GB are decimal.

Subtract wave writes and writes of displaced factors and deferred corners from total temporary writes. Reverse the changes to byte counts due to packing off-diagonal arrays and storing one diagonal triangle. The remainder is all raw assembly writes, including every complete or partial replacement. Subtract the total outputs of replacements to recover the initial logical size. Subtract their inputs instead to get the final size after merging. Peak file space can be larger than the final size.

| Case | Currents | Tolerance | Merges | Written GB | Raw initial GB | Raw final GB | Diagonal min GB | Matrix file peak GB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| Corrected 4 | 75,024 | 3e-05 | 10 | 1.4316 | 1.0926 | 1.0340 | 0.3518 | 0.7090 |
| Loaded 10 | 474,408 | 1e-05 | 184 | 73.2382 | 35.2125 | 23.9355 | 3.5166 | 23.9355 |
| Deferred 4 | 75,024 | 3e-05 | 0 | 1.1894 | 1.0926 | 1.0926 | 0.3518 | 0.7548 |

## Recode the same arrays

For fixed sector lengths and number of leaves, equally sized diagonal leaves up to integer rounding minimize the sum of squared leaf sizes. For n unknowns per sector store that diagonal at half its full byte count plus 4n bytes. Charge the rest at 100/128 of the ordinary single-precision byte count and add one 100-byte allowance per potential array. There are at most two arrays per original off-diagonal strip in the upper triangle. Using a lower bound on diagonal size here gives an upper bound on encoded size. Assume the non-diagonal arrays are contiguous as in the tested path.

Use a file cap of 27.7 GB. Charge the same wave storage as on the actual run. Positive spare means room for additional data. The last column gives the percentage increase in off-diagonal size, relative to the modeled upper estimate, that exhausts the cap without the disposable waves.

| Case | Before merges GB | After merges GB | Waves GB | Spare before GB | Spare before with waves GB | Growth to cap |
|:---|---:|---:|---:|---:|---:|---:|
| Corrected 4 | 0.7549 | 0.7091 | 0.4345 | 26.9451 | 26.5106 | 4655.86% |
| Loaded 10 | 26.5224 | 17.7122 | 2.7478 | 1.1776 | -1.5701 | 4.76% |
| Deferred 4 | 0.7549 | 0.7549 | 0.4345 | 26.9451 | 26.5106 | 4655.86% |

The deferred 4 GHz measurement used 0.7548 GB for the matrix. The predicted upper size from the preceding run was 0.7549 GB.

**Scope of the estimate.** The bound holds only for the same input array sizes. New mesh priority, interpolation acceptance, rank tolerance, memory-driven fallbacks and early merging can change those sizes. Space for paging completed factors depends on the live operator and remaining RAM. A predicted fit for assembly cannot guarantee a completed sweep. The solver keeps the ordinary forecast and runtime guards.

## Reproduce

Use the linked measured records. Run this command in tools/FULL_WAVE.

~~~bash
python -m checks.footprint_report --cap 27.7 results/project_trials.jsonl
~~~
