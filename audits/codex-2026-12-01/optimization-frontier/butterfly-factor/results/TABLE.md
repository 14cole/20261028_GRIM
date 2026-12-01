# Sampled-block sensitivity to representation and local tolerance

| Record | Channel | BF MiB | Ordinary MiB | BF max trace error | Ordinary max trace error | BF cpu ms / 180 RHS | Ordinary cpu ms / 180 RHS |
|---|---|---:|---:|---:|---:|---:|---:|
| combined | TE | 20.079 | 7.078 | 8.11e-08 | 1.204e-07 | 40.25 | 10.79 |
| combined | TM | 20.110 | 7.078 | 3.243e-08 | 6.483e-08 | 38.88 | 11.33 |
| target | TE | 19.350 | 13.547 | 7.824e-13 | 9.991e-13 | 39.40 | 19.78 |
| target | TM | 19.024 | 13.312 | 7.807e-13 | 9.995e-13 | 37.68 | 20.37 |
| shallow | TE | 11.219 | 13.547 | 1.213e-12 | 9.991e-13 | 19.03 | 18.99 |
| shallow | TM | 10.985 | 13.312 | 1.204e-12 | 9.995e-13 | 18.65 | 18.93 |
| shallow_tuned | TE | 14.708 | 13.547 | 9.624e-13 | 9.991e-13 | 24.51 | 20.25 |
| shallow_tuned | TM | 14.438 | 13.312 | 9.536e-13 | 9.995e-13 | 23.77 | 19.45 |
| trace | TE | 16.993 | 10.547 | 4.672e-13 | 9.972e-13 | 32.92 | 18.54 |
| trace | TM | 16.993 | 10.547 | 4.672e-13 | 9.972e-13 | 31.71 | 17.88 |
| trace_loose | TE | 10.849 | 10.547 | 9.155e-13 | 9.972e-13 | 21.56 | 18.46 |
| trace_loose | TM | 10.849 | 10.547 | 9.155e-13 | 9.972e-13 | 23.69 | 19.04 |
| trace_edge | TE | 10.195 | 10.547 | 9.716e-13 | 9.972e-13 | 21.65 | 18.65 |
| trace_edge | TM | 10.195 | 10.547 | 9.716e-13 | 9.972e-13 | 24.98 | 25.87 |
