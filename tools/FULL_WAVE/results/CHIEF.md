# Interior constraints on the finned body

Linux x64 AMD EPYC 9V74 80-Core Processor, 4 threads, shared host with concurrent checks. Use the 100 inch metal assembly and all 360 azimuths in the equatorial plane. The reciprocal electric equation has 20 CHIEF points and 20 different interior check points. Use the survey mesh. Report the maximum held-out electric field, relative to incidence, before and after the least-squares fit. Residual measures the independent projection for the subsidiary linear solves, separate from the boundary correction introduced by the fit. The number on a refusal is the first failed residual. Time and memory for refusals run only up to rejection.

Field differences use the same [finer control](ROCKET.md) as the combined-field study. Compare VV and HH per azimuth. The weak column covers looks more than 40 dB below the control peak. No physical truth is available. The [miss list](chief_misses.csv) contains all differences above 3 dB in magnitude.

| Trial | GHz | s | MiB | Residual | Held before | Held after | Within 1 dB | Over 3 dB | Worst dB | Weak over 3 | Weak worst dB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| chief | 1.5 | 18.43 | 318.7 | 0.0001381 | 0.218 | 0.02145 | 92.44% | 4 | 4.01 | 4 | 4.422 |
| chief | 3 | 32.34 | 676.2 | 0.000497 | refused | – | – | – | – | – | – |
| chief | 4 | 49.83 | 1097.1 | 0.000727 | refused | – | – | – | – | – | – |
| chief64 | 3 | 61.42 | 1158.1 | 6.121e-06 | 0.7629 | 0.06297 | 88.12% | 4 | 3.722 | 23 | 16.18 |
| chief64 | 4 | 87.88 | 1886.5 | 0.000202 | refused | – | – | – | – | – | – |
| chief8 | 4 | 121.08 | 1989.9 | 2.392e-05 | 4.525 | 0.09774 | 95.31% | 2 | 3.332 | 38 | 6.037 |

Use the combined field as the normal closed-metal choice. The fit reduced interior contamination but did not resolve coarse mesh errors. These runs predate the additional warning when the unconstrained solution was unreliable. Current diagnostics also measure the size of the correction per angle.

## Repeat

The initial trial used automatic precision at a rank tolerance of 1e−5. The other trials used double precision and tolerances of 1e−7 and 1e−8. Prepare the reference fields with the commands for ROCKET.md, then run

~~~bash
python -m checks.rocket_suite run chief --options '{"quality":"survey","algorithm":"symmetric","share":0,"chief_points":20}' --ghz 1.5 3 4 > results/rocket_chief.jsonl
python -m checks.rocket_suite run chief64 --ghz 3 4 --options '{"quality":"survey","algorithm":"symmetric","share":0,"chief_points":20,"precision":"double","rank_tolerance":1e-7}' > results/rocket_chief64.jsonl
python -m checks.rocket_suite run chief8 --ghz 4 --options '{"quality":"survey","algorithm":"symmetric","share":0,"chief_points":20,"precision":"double","rank_tolerance":1e-8}' > results/rocket_chief8.jsonl
python -m checks.chief_report --collect
~~~
