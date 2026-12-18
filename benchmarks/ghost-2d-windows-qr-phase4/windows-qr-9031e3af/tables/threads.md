# Thread-budget agreement

[Report](../README.md) · [Cross-thread data](../results/thread_pairs.csv) · [Every angle](../results/columns) · [Input settings](../results/settings.json)

All exact input matches from one thread to four, including independent repetitions in different blocks. Each row below is one channel. Only changes in the delivered X, a field or a gate are listed. ΔF and ΔLU compare the two complex curves using the four-thread dense peak. A gate change counts a direction once even if it changes two metrics. Pass changes use the union of the three limits.

Across 282 run pairs (564 channels), 564 channel solutions have identical fingerprints. A total of 564 channel field curves agree exactly. Changes to a metric affect 56 paired angles. The pass/fail union changes on 42. These are counts over trials, including repeated geometries.

| One thread | Four threads | Pol | X same | ΔF | ΔLU | Over any limit 1 → 4 | Metric changed | Pass changed |
|---|---|---|---|---:|---:|---:|---:|---:|
| coatHighP3t1-t-off | coatHighP3-t-off | VV | True | 0 | 4.44e-13 | 139 → 139 | 2 | 2 |
| coatHighP3t1-t-auto | coatHighP3-t-auto | VV | True | 0 | 4.44e-13 | 140 → 139 | 1 | 1 |
| coatHighP3t1-w-auto | coatHighP3-w-auto | HH | True | 0 | 3.16e-13 | 361 → 361 | 2 | 0 |
| coatHighP3t1-t-qr | coatHighP3-t-qr | VV | True | 0 | 4.44e-13 | 139 → 139 | 2 | 2 |
| again56t1-w-off | coatHighN56P3-w-off | HH | True | 0 | 9.49e-14 | 48 → 50 | 2 | 2 |
| again56t1-w-off | again56t4-w-off | HH | True | 0 | 9.49e-14 | 48 → 50 | 2 | 2 |
| again56t1-w-off | limit56t4-w-off | HH | True | 0 | 9.49e-14 | 48 → 50 | 2 | 2 |
| limit56t1-w-off | coatHighN56P3-w-off | HH | True | 0 | 9.49e-14 | 48 → 50 | 2 | 2 |
| limit56t1-w-off | again56t4-w-off | HH | True | 0 | 9.49e-14 | 48 → 50 | 2 | 2 |
| limit56t1-w-off | limit56t4-w-off | HH | True | 0 | 9.49e-14 | 48 → 50 | 2 | 2 |
| again56t1-w-auto | coatHighN56P3-w-auto | HH | True | 0 | 9.49e-14 | 46 → 45 | 1 | 1 |
| again56t1-w-auto | again56t4-w-auto | HH | True | 0 | 9.49e-14 | 46 → 45 | 1 | 1 |
| again56t1-w-auto | limit56t4-w-auto | HH | True | 0 | 9.49e-14 | 46 → 45 | 1 | 1 |
| limit56t1-w-auto | coatHighN56P3-w-auto | HH | True | 0 | 9.49e-14 | 46 → 45 | 1 | 1 |
| limit56t1-w-auto | again56t4-w-auto | HH | True | 0 | 9.49e-14 | 46 → 45 | 1 | 1 |
| limit56t1-w-auto | limit56t4-w-auto | HH | True | 0 | 9.49e-14 | 46 → 45 | 1 | 1 |
| again56t1-w-qr | coatHighN56P3-w-qr | HH | True | 0 | 9.49e-14 | 48 → 50 | 2 | 2 |
| again56t1-w-qr | again56t4-w-qr | HH | True | 0 | 9.49e-14 | 48 → 50 | 2 | 2 |
| again56t1-w-qr | limit56t4-w-qr | HH | True | 0 | 9.49e-14 | 48 → 50 | 2 | 2 |
| limit56t1-w-qr | coatHighN56P3-w-qr | HH | True | 0 | 9.49e-14 | 48 → 50 | 2 | 2 |
| limit56t1-w-qr | again56t4-w-qr | HH | True | 0 | 9.49e-14 | 48 → 50 | 2 | 2 |
| limit56t1-w-qr | limit56t4-w-qr | HH | True | 0 | 9.49e-14 | 48 → 50 | 2 | 2 |
| again56t1-w-idle | again56t4-w-idle | HH | True | 0 | 9.49e-14 | 46 → 45 | 1 | 1 |
| limit44t1-t-qr | coatHighN44P3-t-qr | VV | True | 0 | 4.34e-13 | 84 → 85 | 1 | 1 |
| limit44t1-t-qr | limit44t4-t-qr | VV | True | 0 | 4.34e-13 | 84 → 85 | 1 | 1 |
| limit50t1-w-auto | coatHighN50P3-w-auto | HH | True | 0 | 9.06e-14 | 118 → 117 | 1 | 1 |
| limit50t1-w-auto | limit50t4-w-auto | HH | True | 0 | 9.06e-14 | 118 → 117 | 1 | 1 |
| limit44t1-s-off | limit44t4-s-off | VV | True | 0 | 4.34e-13 | 361 → 361 | 3 | 0 |
| limit44t1-t-off | limit44t4-t-off | VV | True | 0 | 4.34e-13 | 84 → 85 | 1 | 1 |
| limit44t1-s-auto | limit44t4-s-auto | VV | True | 0 | 4.34e-13 | 361 → 361 | 3 | 0 |
| limit44t1-t-auto | limit44t4-t-auto | VV | True | 0 | 4.34e-13 | 84 → 85 | 1 | 1 |
| limit44t1-s-qr | limit44t4-s-qr | VV | True | 0 | 4.34e-13 | 361 → 361 | 3 | 0 |
| limit50t1-s-off | limit50t4-s-off | VV | True | 0 | 3.51e-13 | 361 → 361 | 1 | 0 |
| limit50t1-s-auto | limit50t4-s-auto | VV | True | 0 | 3.51e-13 | 361 → 361 | 1 | 0 |
| limit50t1-s-qr | limit50t4-s-qr | VV | True | 0 | 3.51e-13 | 361 → 361 | 1 | 0 |
