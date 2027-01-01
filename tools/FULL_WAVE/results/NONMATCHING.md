# PEC where only part of a contact matches

Every box has exact integer or decimal corner coordinates before a 27 mm scale and a translation. Rotate the odd seeds, retain axis alignment otherwise. The original units, box lists and transforms are in [the driver](../checks/nonmatching.py). Ordered uses consecutive solids. Labeled shuffles and reverses individual triangles, retaining block IDs. Mixed uses the same shuffles anonymously.

Compute the reference by slicing along each distinct Cartesian coordinate in the original box lists. Integrate the union volume by summing occupied cells and its surface area by summing jumps in the occupation indicator on each axis. For acceptance, test closure and residual intersections, require one connected exterior except in the gap case and compare winding to occupation at every cell center. Relative volume, relative area and absolute winding errors must each be below 1e−9. For invalid geometry require a refusal.

Linux x64 on AMD EPYC 9V74 80-Core Processor, one low-priority worker on a shared four-core quota. Seconds sum geometry and checks after construction of each test, peak RSS in MiB includes previous cases in that process. A geometry success gives no bound on the resulting field error.

Raw uses the earlier contact recovery. Regular also splits at edges with more than two incident triangles and checks each group for closure. Recovered also allows another ordinary solid union after discarding paired internal faces. Canonical, when present, additionally stabilizes the order of overlapping solids.

| Test | Mode | Valid | Refused valid | Wrong accepted | Invalid | Refused invalid | Max area | Max volume | Max winding | s | MiB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [raw](nonmatching_raw.jsonl) | ordered | 56 | 0 | 0 | 20 | 20 | 6.6613e-16 | 1.1102e-15 | 2.5822e-12 | 5.2059 | 64.15 |
| [raw](nonmatching_raw.jsonl) | labeled | 56 | 0 | 0 | 20 | 20 | 6.6613e-16 | 1.3323e-15 | 2.5819e-12 | 4.7271 | 64.15 |
| [raw](nonmatching_raw.jsonl) | mixed | 56 | 44 | 0 | 20 | 20 | 4.4409e-16 | 8.8818e-16 | 4.3333e-13 | 1.4061 | 64.15 |
| [raw](nonmatching_raw.jsonl) | all | 168 | 44 | 0 | 60 | 60 | 6.6613e-16 | 1.3323e-15 | 2.5822e-12 | 11.3391 | 64.15 |
| [regular](nonmatching_regular.jsonl) | ordered | 56 | 0 | 0 | 20 | 20 | 6.6613e-16 | 1.1102e-15 | 2.5822e-12 | 5.1571 | 64.26 |
| [regular](nonmatching_regular.jsonl) | labeled | 56 | 0 | 0 | 20 | 20 | 6.6613e-16 | 1.3323e-15 | 2.5819e-12 | 5.7673 | 64.26 |
| [regular](nonmatching_regular.jsonl) | mixed | 56 | 4 | 0 | 20 | 20 | 8.8818e-16 | 1.3323e-15 | 4.3333e-13 | 5.6495 | 64.26 |
| [regular](nonmatching_regular.jsonl) | all | 168 | 4 | 0 | 60 | 60 | 8.8818e-16 | 1.3323e-15 | 2.5822e-12 | 16.5738 | 64.26 |
| [recovered](nonmatching_recovered.jsonl) | ordered | 56 | 0 | 0 | 20 | 20 | 6.6613e-16 | 1.1102e-15 | 2.5822e-12 | 4.7752 | 63.98 |
| [recovered](nonmatching_recovered.jsonl) | labeled | 56 | 0 | 0 | 20 | 20 | 6.6613e-16 | 1.3323e-15 | 2.5819e-12 | 4.5538 | 63.98 |
| [recovered](nonmatching_recovered.jsonl) | mixed | 56 | 0 | 0 | 20 | 20 | 8.8818e-16 | 1.3323e-15 | 4.3333e-13 | 5.2434 | 63.98 |
| [recovered](nonmatching_recovered.jsonl) | all | 168 | 0 | 0 | 60 | 60 | 8.8818e-16 | 1.3323e-15 | 2.5822e-12 | 14.5724 | 63.98 |

## Mixed triangles by input

Each entry counts correct outcomes among four seeds. No numerical union is expected for an invalid input. The narrow notch is 2.7 μm and the open gap is 27 μm. This checks only the geometric preprocessing.

| Input | Valid | raw | regular | recovered |
|:---|:---|---:|---:|---:|
| corner-union | yes | 0 | 4 | 4 |
| edge-union | yes | 0 | 4 | 4 |
| edge-touch | yes | 0 | 4 | 4 |
| point-touch | yes | 0 | 4 | 4 |
| opposite-ends | yes | 0 | 4 | 4 |
| nested | yes | 0 | 4 | 4 |
| buried | yes | 0 | 4 | 4 |
| cross | yes | 4 | 4 | 4 |
| notch | yes | 0 | 4 | 4 |
| sliver | yes | 4 | 4 | 4 |
| gap | yes | 4 | 4 | 4 |
| stair | yes | 0 | 4 | 4 |
| duplicate-side | yes | 0 | 0 | 4 |
| three-at-line | yes | 0 | 4 | 4 |
| vertex-only | no | 4 | 4 | 4 |
| edge-only | no | 4 | 4 | 4 |
| partial-line | no | 4 | 4 | 4 |
| invalid-hole | no | 4 | 4 | 4 |
| invalid-flap | no | 4 | 4 | 4 |

## Repeat in tools/FULL_WAVE

Use `d7e5074` for raw. Carry the records to the reporting checkout.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
nice -n 19 python -m checks.nonmatching >results/nonmatching_raw.jsonl
nice -n 19 python -m checks.nonmatching --regular-only >results/nonmatching_regular.jsonl
nice -n 19 python -m checks.nonmatching >results/nonmatching_recovered.jsonl
python -m checks.nonmatching_report
~~~
