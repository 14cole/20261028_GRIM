# Loading finely tessellated CAD surfaces

Linux x64, AMD EPYC 9V74 80-Core Processor, one lower-priority worker on a shared four-core quota. The same patch has 256 by 256 quadrilaterals with integer coordinates, split into 131,072 triangles. Binary and text STL store all triangles. Indexed FACET stores zero-based point IDs and quads. The multipart FACET uses one-based connectivity and two materials. Check a digest of **all** float64 coordinates, int64 block indices and names against generated source arrays, including triangle order and the diagonal split. The three unlabeled versions must agree exactly. There is no field solve.

Wall and CPU are median seconds across three fresh processes after imports. MiB is the largest process peak including checks. Polls count calls to a stop callback returning false. Errors count differing arrays or labels. Timing variations include changes in shared CPU load.

* [Before](input_before.jsonl) uses Python lists for text input and validates the surface with whole arrays.
* [Poll](input_poll.jsonl) adds stop checks in read loops, slab reads and area checks, and flat double arrays for the text formats.
* [Bulk](input_bulk.jsonl) keeps the stop checks, packs each FACET point once, copies its bytes for each corner and reduces each coordinate separately.

| File | Version | File MB | Wall s | CPU s | Peak MiB | Polls | Errors |
|:---|:---|---:|---:|---:|---:|---:|---:|
| binary | before | 6.554 | 0.0814 | 0.0692 | 85.2 | 0 | 0 |
| binary | poll | 6.554 | 0.1028 | 0.0736 | 74.1 | 10 | 0 |
| binary | bulk | 6.554 | 0.0454 | 0.0257 | 74.1 | 10 | 0 |
| ascii | before | 12.665 | 2.1256 | 1.9018 | 176.6 | 0 | 0 |
| ascii | poll | 12.665 | 0.7928 | 0.7903 | 74.0 | 231 | 0 |
| ascii | bulk | 12.665 | 0.9953 | 0.8154 | 74.0 | 231 | 0 |
| indexed | before | 2.927 | 1.0011 | 0.8064 | 113.2 | 0 | 0 |
| indexed | poll | 2.927 | 1.0897 | 0.8542 | 87.8 | 39 | 0 |
| indexed | bulk | 2.927 | 0.6170 | 0.4162 | 83.0 | 39 | 0 |
| parts | before | 2.291 | 1.2918 | 1.1578 | 119.0 | 0 | 0 |
| parts | poll | 2.291 | 1.2470 | 1.0317 | 91.8 | 44 | 0 |
| parts | bulk | 2.291 | 0.4774 | 0.3790 | 86.0 | 44 | 0 |

## Repeat in tools/FULL_WAVE

Use the code at `0ad9ee4` for `before`, `4b33ddf` for `poll` and current code for `bulk`. Set the tag accordingly and run the loop in each checkout. Keep the records together to rescore with the final two commands on current code. Tests include cancellation inside STL, indexed FACET, classic Exodus and HDF5 Exodus.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
tag=bulk
python -m checks.input_trial prepare
for trial in 1 2 3; do
  for kind in binary ascii indexed parts; do
    nice -n 19 python -m checks.input_trial "$kind" "$tag" --trial "$trial" || exit
  done
done >"results/input_$tag.jsonl"
python -m checks.input_report
python -m unittest checks.test_files
~~~
