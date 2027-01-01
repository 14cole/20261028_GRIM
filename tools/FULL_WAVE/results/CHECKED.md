# Did the finned-body check identify the misses?

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota and four BLAS and native workers. Use the public verify option and both numerical controls from [CURRENT](CURRENT.md). The 100 inch assembly rocket uses VV and HH at every integer azimuth in the equatorial cut. Include the cost of both meshes, all four fields and diagnostics. RSS is the peak process footprint. The regular default can interpolate angles while verification requests the complete cut directly. Compare its complex field against the first grid using the first peak. Edge ratio is the area-weighted RMS longest edge on grid two divided by that on grid one. The two maxima use the live floor across all channels including cross-polar nulls.

| GHz | Wall s | MiB | First dof | Second dof | Edge ratio | Δ default / peak | Band change dB | Weak change dB | Grid ΔF / peak | Alerts |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.5 | 135.42 | 1497.4 | 14,544 | 23,112 | 0.7794 | 1.389e-12 | 1.1543 | 1.0473 | 0.003425 | 3 |
| 3 | 838.22 | 2959.1 | 44,748 | 75,996 | 0.7529 | 6.302e-20 | 1.3077 | 5.4665 | 0.003312 | 4 |
| 4 | 1943.78 | 6090.9 | 78,852 | 131,664 | 0.7463 | 3.545e-20 | 1.0599 | 2.7935 | 0.00153 | 4 |

## Individual alerts on VV and HH

Score each mesh against the control alone. Through the −40 dB control floor and below, count the differences above 3 dB. Flags are computed only from the two recorded grids, using the larger local amplitude and the fine peak. Above the −80 dB noise floor, the magnitude flag uses 1 dB through the main floor and 3 dB below. Either includes the [complex test](COHERENCE.md). Show all flags, misses, misses found by each test, remaining misses, and the largest absolute discrepancy at any quiet sample. Global warnings are excluded from this sample test. A zero quiet maximum can mean no quiet samples. The controls can have errors too.

| GHz | Control | Mesh | Group | Samples | Flags | >3 dB | Magnitude | Either | Unflagged | Worst quiet dB |
|---:|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|
| 1.5 | original | coarse | band | 716 | 4 | 0 | 0 | 0 | 0 | 1.2215 |
| 1.5 | original | coarse | weak | 4 | 0 | 0 | 0 | 0 | 0 | 1.1053 |
| 1.5 | original | fine | band | 716 | 4 | 0 | 0 | 0 | 0 | 0.6218 |
| 1.5 | original | fine | weak | 4 | 0 | 0 | 0 | 0 | 0 | 0.6231 |
| 1.5 | tight | coarse | band | 716 | 4 | 0 | 0 | 0 | 0 | 1.0291 |
| 1.5 | tight | coarse | weak | 4 | 0 | 0 | 0 | 0 | 0 | 1.3083 |
| 1.5 | tight | fine | band | 716 | 4 | 0 | 0 | 0 | 0 | 0.5422 |
| 1.5 | tight | fine | weak | 4 | 0 | 0 | 0 | 0 | 0 | 0.7966 |
| 3 | original | coarse | band | 648 | 6 | 0 | 0 | 0 | 0 | 1.0800 |
| 3 | original | coarse | weak | 72 | 8 | 2 | 2 | 2 | 0 | 1.6949 |
| 3 | original | fine | band | 648 | 6 | 0 | 0 | 0 | 0 | 0.7791 |
| 3 | original | fine | weak | 72 | 8 | 4 | 4 | 4 | 0 | 2.3238 |
| 3 | tight | coarse | band | 656 | 6 | 0 | 0 | 0 | 0 | 1.0011 |
| 3 | tight | coarse | weak | 64 | 8 | 6 | 6 | 6 | 0 | 1.8311 |
| 3 | tight | fine | band | 656 | 6 | 0 | 0 | 0 | 0 | 0.3602 |
| 3 | tight | fine | weak | 64 | 8 | 0 | 0 | 0 | 0 | 0.7979 |
| 4 | original | coarse | band | 512 | 4 | 0 | 0 | 0 | 0 | 0.6083 |
| 4 | original | coarse | weak | 208 | 8 | 4 | 0 | 2 | 2 | 3.1019 |
| 4 | original | fine | band | 512 | 4 | 0 | 0 | 0 | 0 | 0.2840 |
| 4 | original | fine | weak | 208 | 8 | 0 | 0 | 0 | 0 | 2.2047 |
| 4 | tight | coarse | band | 514 | 4 | 0 | 0 | 0 | 0 | 0.5990 |
| 4 | tight | coarse | weak | 206 | 8 | 0 | 0 | 0 | 0 | 2.8290 |
| 4 | tight | fine | band | 514 | 4 | 0 | 0 | 0 | 0 | 0.3275 |
| 4 | tight | fine | weak | 206 | 8 | 0 | 0 | 0 | 0 | 1.1796 |

See [all misses](checked_misses.csv), [first grids](checked_samples.csv), [final fields](current_fields.csv) and [full diagnostics](checked_runs.jsonl).

## Repeat in tools/FULL_WAVE

Follow CURRENT for the historical fields and collect that report including the checked runs before using `--collect` below. To use the committed data run the final line without `--collect`.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -m checks.current checked >results/checked_runs.jsonl
python -m checks.current_report --collect results/current_runs.jsonl results/current_tight.jsonl results/checked_runs.jsonl --external results/equal.jsonl results/equal_more.jsonl
python -m checks.checked_report --collect
~~~
