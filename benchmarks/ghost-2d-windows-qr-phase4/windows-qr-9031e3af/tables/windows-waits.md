# Low CPU activity in the instrumented repeats

[Method](../METHOD.md#separating-process-waits-from-sampling-gaps) · [All intervals](../results/latency/slow_windows.csv) · [Interpreter samples](../results/latency/stages.csv.gz) · [Thread states](../results/latency/threads.csv.gz) · [Counter samples](../results/latency/counters.csv.gz)

These are the repeat observations only. The worker starts a new interval when cumulative process CPU grows by more than 31.25 ms. This table includes each interval lasting at least one second, ending at the last qualifying worker sample. Duration is elapsed time including gaps between observations. A stack sampled twice on a write does not establish that the same write continued uninterrupted. CPU measures the change observed by the worker, in milliseconds. Main CPU uses the main thread’s own readings around the reset and may have a slightly different sampling interval.

The stack column is the most frequent location at the Python level. Counts show matching frames over all snapshots within this interval. Thread states are independently observed .NET states of the main thread. The three largest gaps in seconds include interval boundaries, in the order Python, thread sampler and parent counter. Write and read deltas use only counter samples inside the window. Process I/O includes observer logs and can be charged upon completion of an operation. The CSV also gives the changes including a neighboring sample on either side. State labels do not identify a unique kernel wait reason.

| Worker | Start, s | Elapsed, s | CPU ms | Main ms | Python location | Count | Main states | Max gaps, s | Written / read bytes |
|---|---:|---:|---:|---:|---|---:|---|---:|---:|
| air10t4-lu | 56.510 | 9.523 | 31.25 | 31.25 | Residual write | 30/30 | Wait/Executive=61 | 0.71 / 0.17 / 0.11 | 58,234,243 / 0 |
| air9t4-lu | 102.378 | 7.363 | 31.25 | 0.00 | Residual write | 5/5 | Wait/Executive=47 | 5.23 / 0.17 / 0.11 | 8,591 / 0 |
| air9t4-lu | 81.604 | 3.805 | 31.25 | 31.25 | Residual write | 4/4 | Wait/Executive=24 | 2.17 / 0.17 / 0.11 | 52,457,182 / 0 |
| air9t4-lu | 10.122 | 3.550 | 31.25 | 15.62 | tempfile.py/func_wrapper/554 | 4/4 | Wait/Executive=23 | 2.05 / 0.17 / 0.11 | 3,595,880 / 0 |
| air9t4-lu | 92.169 | 2.355 | 31.25 | 15.62 | Residual write | 10/10 | Wait/Executive=13, Running=2 | 0.27 / 0.16 / 0.11 | 104,923,946 / 0 |
| air9t4-lu | 68.030 | 1.819 | 31.25 | 31.25 | Residual write | 8/8 | Wait/Executive=11, Running=1 | 0.26 / 0.16 / 0.11 | 78,692,499 / 0 |
| air10t4-lu | 67.576 | 1.584 | 31.25 | 31.25 | Residual write | 6/7 | Wait/Executive=9, Standby=1 | 0.27 / 0.16 / 0.11 | 58,177,348 / 0 |
| air9t4-lu | 129.730 | 1.575 | 31.25 | 31.25 | Residual write | 7/7 | Wait/Executive=9, Wait/Unknown=1 | 0.27 / 0.16 / 0.11 | 78,689,967 / 0 |
| air9t4-lu | 54.088 | 1.438 | 31.25 | 31.25 | Residual write | 4/4 | Wait/Executive=9 | 0.69 / 0.16 / 0.11 | 52,458,698 / 0 |
| air9t4-lu | 126.308 | 1.323 | 31.25 | 31.25 | Residual write | 6/6 | Wait/Executive=8 | 0.27 / 0.16 / 0.11 | 52,460,918 / 0 |
| air9t4-lu | 131.568 | 1.322 | 31.25 | 31.25 | Residual write | 6/6 | Wait/Executive=8 | 0.27 / 0.17 / 0.11 | 52,460,884 / 0 |
| air9t4-lu | 110.754 | 1.310 | 31.25 | 31.25 | Residual write | 6/6 | Wait/Executive=8 | 0.27 / 0.17 / 0.11 | 52,461,004 / 0 |
| air10t4-lu | 54.937 | 1.309 | 31.25 | 31.25 | Residual write | 6/6 | Wait/Executive=9 | 0.27 / 0.16 / 0.11 | 58,175,148 / 0 |
| air9t4-lu | 35.821 | 1.297 | 31.25 | 31.25 | Residual write | 6/6 | Wait/Executive=6, Running=2 | 0.27 / 0.16 / 0.11 | 52,461,222 / 0 |
| air9t4-lu | 94.789 | 1.295 | 31.25 | 31.25 | Residual write | 6/6 | Wait/Executive=8 | 0.26 / 0.16 / 0.11 | 52,460,978 / 0 |
| air9t4-lu | 134.995 | 1.061 | 31.25 | 31.25 | Residual write | 5/5 | Wait/Executive=7 | 0.27 / 0.16 / 0.11 | 52,458,486 / 0 |
| air9t4-lu | 65.653 | 1.059 | 31.25 | 15.62 | Residual write | 4/5 | Wait/Executive=7 | 0.27 / 0.16 / 0.11 | 52,458,517 / 0 |
| air10t4-lu | 53.087 | 1.056 | 31.25 | 31.25 | Residual write | 5/5 | Wait/Executive=7 | 0.27 / 0.17 / 0.11 | 58,172,642 / 0 |
| air9t4-lu | 96.337 | 1.056 | 31.25 | 31.25 | Residual write | 5/5 | Wait/Executive=6, Running=1 | 0.27 / 0.16 / 0.11 | 52,458,599 / 0 |
| air9t4-lu | 137.893 | 1.046 | 31.25 | 31.25 | Residual write | 4/5 | Wait/Executive=6 | 0.27 / 0.17 / 0.11 | 52,458,478 / 0 |
| air9t4-lu | 127.894 | 1.045 | 31.25 | 31.25 | Residual write | 5/5 | Wait/Executive=7 | 0.26 / 0.17 / 0.11 | 52,458,555 / 0 |
| air9t4-lu | 85.674 | 1.044 | 31.25 | 31.25 | Residual write | 5/5 | Wait/Executive=6 | 0.26 / 0.17 / 0.11 | 52,458,603 / 0 |
| air9t4-lu | 86.982 | 1.040 | 31.25 | 31.25 | Residual write | 5/5 | Wait/Executive=7 | 0.26 / 0.16 / 0.11 | 52,458,601 / 0 |
| air9t4-lu | 63.324 | 1.035 | 31.25 | 0.00 | Residual write | 5/5 | Wait/Executive=7 | 0.27 / 0.16 / 0.11 | 52,458,601 / 0 |
| air9t4-lu | 56.546 | 1.030 | 31.25 | 31.25 | Residual write | 5/5 | Wait/Executive=5, Running=1 | 0.27 / 0.16 / 0.11 | 52,458,702 / 0 |
| air10t4-lu | 66.296 | 1.016 | 15.62 | 0.00 | Residual write | 5/5 | Wait/Executive=6 | 0.27 / 0.16 / 0.11 | 5,224 / 0 |
