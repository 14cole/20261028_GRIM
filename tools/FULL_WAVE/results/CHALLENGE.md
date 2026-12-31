# Geometry challenge

Linux x64 on AMD EPYC 9V74 80-Core Processor with 4 threads. Times and high-water memory are per process, including the solve, with other experiments running on the shared processor. Use these runs to evaluate errors and robustness. Each solution uses the STL without manual repairs, 181 azimuths and four elevations. Only the open can and square plate are explicitly declared sheets. Only can_in_millimeters uses millimeters. The remaining lengths are meters.

Scores use all polarizations for which a control is available. Treat reference magnitudes below 1e−12 of the joint peak as numerical zeros and report maximum predicted leakage separately. Weak means more than 40 dB below the same peak. See [all nonzero misses over 3 dB](challenge_misses.csv). A mesh difference is a sensitivity check. It cannot establish true scattering error. The controls and solver diagnostics in odd_prepare.jsonl, odd_runs.jsonl and odd_all.jsonl retain full precision.

| Input | GHz | Control | Channels | s | MiB | Through floor | Within 1 dB | >3 dB | Worst dB | Weak | Weak >3 | Weak worst dB | Zeros | Max leak m | Complex / peak |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| two_balls_apart | 0.75 | vector spherical multipoles | 4 | 24.26 | 426.6 | 2408 | 100.00% | 0 | 0.4577 | 108 | 0 | 0.1776 | 380 | 5.21e-07 | 0.01498 |
| ball_in_ball | 0.5 | Mie sphere | 4 | 21.30 | 172.2 | 1448 | 100.00% | 0 | 0.0217 | 0 | 0 | 0.0000 | 1448 | 3.95e-07 | 0.003031 |
| fins_go_into_can | 0.75 | finer mesh of independent exterior | 4 | 16.29 | 395.7 | 2514 | 100.00% | 0 | 0.6280 | 8 | 0 | 2.6193 | 374 | 7.27e-18 | 0.007779 |
| fin_touches_can | 0.75 | finer mesh of independent exterior | 4 | 40.69 | 442.2 | 2510 | 100.00% | 0 | 0.3013 | 24 | 0 | 0.5282 | 362 | 6.99e-18 | 0.00476 |
| box_stands_on_box | 0.75 | finer mesh of independent exterior | 4 | 14.03 | 211.3 | 2792 | 100.00% | 0 | 0.0318 | 64 | 0 | 0.0318 | 40 | 3.16e-17 | 0.002075 |
| boxes_cross | 0.75 | finer mesh of independent exterior | 4 | 47.22 | 612.2 | 2888 | 100.00% | 0 | 0.2134 | 8 | 5 | 7.8170 | 0 | 0 | 0.003607 |
| can_without_lid | 0.75 | GHOST meridian | 4 | 18.28 | 171.0 | 2428 | 99.92% | 0 | 1.3210 | 88 | 0 | 0.5745 | 380 | 2.01e-05 | 0.02131 |
| can_some_faces_turned | 0.75 | GHOST can | 2 | 18.99 | 215.9 | 1448 | 100.00% | 0 | 0.1174 | 0 | 0 | 0.0000 | 0 | 0 | 0.01164 |
| can_inside_out | 0.75 | GHOST can | 2 | 8.62 | 218.0 | 1448 | 100.00% | 0 | 0.1174 | 0 | 0 | 0.0000 | 0 | 0 | 0.01164 |
| can_some_triangles_twice | 0.75 | GHOST can | 2 | 10.87 | 395.5 | 1448 | 100.00% | 0 | 0.1285 | 0 | 0 | 0.0000 | 0 | 0 | 0.01235 |
| can_in_millimeters | 0.75 | GHOST can | 2 | 6.75 | 216.9 | 1448 | 100.00% | 0 | 0.1174 | 0 | 0 | 0.0000 | 0 | 0 | 0.01164 |
| open_square_plate | 0.75 | finer mesh | 4 | 4.73 | 155.2 | 2307 | 100.00% | 0 | 0.1968 | 16 | 0 | 0.0860 | 573 | 2.45e-17 | 0.01465 |
| plate_2_in_thick | 0.75 | finer mesh | 4 | 6.95 | 255.7 | 2502 | 100.00% | 0 | 0.5649 | 14 | 0 | 0.2281 | 380 | 3.44e-17 | 0.005849 |
| plate_half_inch_thick | 0.75 | finer mesh | 4 | 6.69 | 229.7 | 2442 | 100.00% | 0 | 0.4695 | 74 | 0 | 2.2227 | 380 | 3.36e-17 | 0.006491 |

## Expected refusals and solver warnings

* boxes_meet_at_corner refused in 0.184 s, 61.2 MiB. Unable to join solids. Solids share just a point. Give them finite contact area or a gap
* boxes_meet_at_edge refused in 0.377 s, 61.2 MiB. Unable to join solids. More than two faces share an edge. Declare a sheet junction or separate the solids
* can_one_triangle_missing refused in 0.251 s, 61.1 MiB. Open rim or missing triangle. Declare an open sheet explicitly or close the solid
* plate_half_inch_thick — Exterior fields fail to cancel inside the body (maximum 0.341 times the incident field). Check mesh resolution, resonances and material interfaces

## Generating comparison fields

The closed can and sphere use the original controls. The open can uses GHOST with a polarization rotation. The pair of spheres uses independent vector spherical waves. The two box unions and two fin contacts use independently constructed exteriors from checks/odd.py, followed by a fine solve. The other plates use the same nominal shape with finer elements. Times below cover the finer control calls. The stability column gives the maximum VV or HH change through the floor between two orders, where available. For the remaining finer controls the only error comparison is with the standard runs above.

| Input | Control | s | MiB | Stability dB |
|:---|:---|---:|---:|---:|
| two_balls_apart | vector spherical multipoles | 1.19 | 212.4 | 2.978e-08 |
| fins_go_into_can | finer mesh of independent exterior | 25.77 | 765.5 | – |
| fin_touches_can | finer mesh of independent exterior | 21.34 | 935.2 | – |
| box_stands_on_box | finer mesh of independent exterior | 10.60 | 375.8 | – |
| boxes_cross | finer mesh of independent exterior | 187.94 | 2185.4 | – |
| can_without_lid | GHOST meridian | 13.57 | 134.6 | 0.1304 |
| open_square_plate | finer mesh | 49.88 | 271.5 | – |
| plate_2_in_thick | finer mesh | 38.73 | 402.2 | – |
| plate_half_inch_thick | finer mesh | 36.34 | 359.1 | – |

## Follow-up on the repeated principal moment

The table above predates the sixth-moment orientation check. For the intersecting boxes the line of sight at 45° lies in a reflection plane. Both cross-polar amplitudes should vanish. The earlier finer mesh and the tested mesh both leaked there. With the additional alignment check the solver finds that plane, including on the independently constructed exterior. Of 2888 nonzero returns the worst change is 0.2184 dB, with 0 over 3 dB. At the 8 geometric zeros the largest computed amplitude is 6.302e-17 m. Same hardware and thread count. The finer reference took 59.43 s at 1234.6 MiB, the test 9.35 s at 464.1 MiB. The [repeat miss file](mirror_misses.csv) uses the same zero rule.

## Reproduce in tools/FULL_WAVE

For the original inputs and algorithms use commit 69f7e51. Run the mirror repeat on the updated branch. Use the same root fixture command in both checkouts.

```bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python orchestration/checks/full_wave/bodies.py ../.. scratch/fixtures odd
python -m checks.challenge --prepare > results/odd_prepare.jsonl
python -m checks.challenge --solve > results/odd_runs.jsonl
python -m checks.challenge > results/odd_all.jsonl
python -m checks.challenge --prepare boxes_cross --tag mirror > results/mirror_prep.jsonl
python -m checks.challenge --solve boxes_cross --tag mirror > results/mirror_run.jsonl
python -m checks.challenge boxes_cross --tag mirror --misses results/mirror_misses.csv > results/mirror_all.jsonl
python -m checks.challenge_report
```
