# R8 · The edge at a joint depends on the other frequencies

**Adding 1 GHz changed the 3.4 GHz answer by more than 3 dB on 18 of 360 samples with one bounce and on 16 with automatic bounces.** This is a narrow threshold case in the joint calculation at `c7edff98`. The maximum frequency stayed fixed.

Run `python -B PO_REVIEW_2/R8/joint.py` at the repository root. It creates temporary ASCII STL files in meters, calls `estimate_body_from_mesh`, reads the saved complex fields, and records [every look](joint.csv), the [contact diagnostics](threshold.csv), and the chart. The test ran on Linux with Python 3.12, NumPy 2.3.5 and SciPy 1.17.0. It uses one worker.

![Level and difference at both polarizations](joint.png)

## Reproducer

Two closed metal boxes, 12 triangles each, touch at x = 0. In millimeters the first spans (−200, 0, 0) to (0, 110, 60) and the second (0, 0, 0) to (170, 110, 68.835). Their tops differ by 8.835 mm. The mesh is identical between calls. Elevation is 40°, azimuth 0° through 358° by 2° from +x toward +y. Depth is below the peak over both channels of the single-frequency cut for each mesh and bounce setting.

| Bounces | Azimuth | Pol | 3.4 GHz alone, dBsm | With 1 GHz, dBsm | Sweep minus alone, dB | Depth, dB |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| 1 | 166° | VV | −33.705 | −38.139 | −4.434 | 22.232 |
| 1 | 16° | VV | −39.290 | −44.781 | −5.491 | 27.817 |
| 1 | 144° | HH | −55.175 | −60.760 | −5.585 | 43.702 |
| Auto | 144° | HH | −47.301 | −53.597 | −6.296 | 35.828 |

Codex built the test outside GRIM. The comparator is GRIM's own result at one frequency. The physical difference from adding another independent frequency is exactly zero. Absolute electromagnetic error remains unknown. A discrepancy does not tell which answer is closer to a physical measurement.

| Bounces and pol | 0–10 dB | 10–20 | 20–30 | 30–40 | 40–50 | 50–60 | All |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 VV | 0/14 | 0/56 | 8/86 | 4/20 | 0/4 | — | 12/180 |
| 1 HH | 0/33 | 0/67 | 0/64 | 0/8 | 4/6 | 2/2 | 6/180 |
| Auto VV | 0/23 | 0/62 | 4/73 | 6/18 | 0/4 | — | 10/180 |
| Auto HH | 0/25 | 0/71 | 2/68 | 2/12 | 0/2 | 2/2 | 6/180 |

Counts use absolute discrepancy strictly over 3 dB. Intervals include the lower endpoint. No deeper samples occurred. Reversing all six face diagonals of the second box gave the same one-bounce counts. One bounce bypasses the ray splitting and trial bounce normals.

## Why

[The joint code](../../GRIM_Backend/po/calculation/joints.py#L207-L286) searches to the largest distance required by any frequency. It doubles the distance until it finds contact, then bisects and returns the upper endpoint. Each wavelength rung compares that endpoint with its own distance. A larger search limit can change the bisection bracket. The stopping tolerance here is 0.25 × 0.00025 × 370 mm = 0.023125 mm.

| 3.4 GHz calculation | Search limit, mm | Contact upper endpoint, mm | Relevant cutoff, mm | Effective edge length, mm | Effective lift, mm |
| --- | ---: | ---: | ---: | ---: | ---: |
| Alone | 8.838835 | 8.838835 | 8.838835 | 0.770 | 8.777 |
| With 1 GHz | 35.355339 | 8.845313 | 8.838835 | 110.000 | 0.000 |

The physical step is just below that cutoff. The effective edge length sums each edge piece times its share weighted over the two interpolation rungs. Lift is the similarly weighted low-step height. The length and the lift change together, before tracing any bounced rays.

On the 0.001 mm search grid around the cutoff, the 3.4 GHz effective length changed by more than 1 mm for steps 8.834 through 8.838 mm. At 8.830 and 8.840 mm the level differences stayed below 0.000001 dB. At a separate cutoff, a 6.250 mm step gave 2/180 discrepancies in HH at 5 GHz, both 20–30 dB down, and 0/180 in VV. At 196° HH that was −37.071 to −34.035 dBsm, +3.036 dB, 27.244 dB down. The 12.500 mm step at 2.4 GHz gave 0/360. These are deliberately selected threshold cases, so the counts cannot estimate prevalence.

**Candidate software change.** When a bracket straddles a required cutoff, test contact at that exact distance before assigning the edge. A regression should compare joint edge shares and low-step heights for one frequency and for a larger frequency list. No fix was implemented or timed here.
