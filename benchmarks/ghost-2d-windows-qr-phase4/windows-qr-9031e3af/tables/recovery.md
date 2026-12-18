# Angular recovery and retries

[Report](../README.md) · [All routes](../results/routing.csv.gz) · [Recovery records](../results/recovery.csv)

These times come from instrumented runs. The timer through the check includes QR, basis solves and checks. Retry is the subsequent full solve. Angular is the inclusive time. The final misses refer to the returned columns after recovery. Separate clean paired totals include the cost of all real recoveries.

| Run | Pol | Start / width | Reason | New rank | Failed | Peak checked | Peak sampled | Through check s | Retry s | Angular s | Returned misses |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| unpatched9-s-auto | HH | 0 / 256 | check rejection | 77 | 25 | 1.87e-12 | 2.31e-14 | 3.65 | 5.95 | 9.61 | 0 |
| unpatched8-s-auto | HH | 0 / 256 | check rejection | 73 | 5 | 1.19e-12 | 1.08e-12 | 2.9 | 5.06 | 7.98 | 0 |
| unpatched10-s-auto | HH | 0 / 256 | check rejection | 83 | 17 | 1.91e-12 | 1.66e-14 | 4.39 | 6.72 | 11.1 | 0 |
| air9t4-s-auto | HH | 0 / 256 | check rejection | 77 | 25 | 1.87e-12 | 1.66e-14 | 3.63 | 5.89 | 9.53 | 0 |
| air9t4-s-idle | HH | 0 / 256 | check rejection | 77 | 25 | 1.87e-12 | 1.74e-13 | 3.62 | 5.89 | 9.52 | 0 |
| air9t4-w-auto | HH | 0 / 256 | check rejection | 77 | 25 | 1.87e-12 | 2.03e-14 | 3.69 | 5.99 | 9.68 | 0 |
| air9t4-w-idle | HH | 0 / 256 | check rejection | 77 | 25 | 1.87e-12 | 1.39e-14 | 3.66 | 6.09 | 9.76 | 0 |
| air8t4-s-auto | HH | 0 / 256 | check rejection | 73 | 5 | 1.19e-12 | 6.13e-13 | 2.88 | 5.02 | 7.91 | 0 |
| air8t4-w-auto | HH | 0 / 256 | check rejection | 73 | 5 | 1.19e-12 | 4.02e-14 | 2.91 | 5.06 | 7.98 | 0 |
| air10t4-s-auto | HH | 0 / 256 | check rejection | 83 | 17 | 1.91e-12 | 1.38e-14 | 4.27 | 6.6 | 10.9 | 0 |
| air10t4-w-auto | HH | 0 / 256 | check rejection | 83 | 17 | 1.91e-12 | 2.3e-13 | 4.39 | 6.7 | 11.1 | 0 |
| air10t1-s-auto | HH | 0 / 256 | check rejection | 83 | 17 | 1.91e-12 | 5.11e-13 | 6.16 | 9.75 | 15.9 | 0 |
| air10t1-w-auto | HH | 0 / 256 | check rejection | 83 | 17 | 1.91e-12 | 8.61e-15 | 6.26 | 9.93 | 16.2 | 0 |
| air9t1-s-auto | HH | 0 / 256 | check rejection | 77 | 25 | 1.87e-12 | 1.21e-14 | 5.34 | 8.99 | 14.3 | 0 |
| air9t1-w-auto | HH | 0 / 256 | check rejection | 77 | 25 | 1.87e-12 | 1.7e-13 | 5.46 | 9.2 | 14.7 | 0 |
| air8t1-s-auto | HH | 0 / 256 | check rejection | 73 | 5 | 1.19e-12 | 1.37e-14 | 4.33 | 7.57 | 11.9 | 0 |
| air8t1-w-auto | HH | 0 / 256 | check rejection | 73 | 5 | 1.19e-12 | 1.48e-14 | 5.5 | 9.1 | 14.6 | 0 |
