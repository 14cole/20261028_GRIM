# PO SOLVER CROSS REVIEW 2 (Codex): R6

**Verdict.** Twelve meshes of one sphere differed by at most 0.1181 dB per look, yet 6,228 of the 23,760 matched pairs per polarization fell on opposite sides of the 3 dB accuracy threshold.

## A comparison with a known tie

Codex used one ideal 25 mm radius conducting sphere at 3 GHz, elevation 0°, in the PO setting at `c7edff98`. The 12 binary STL meshes had 528 to 4,488 triangles. The physical object was the same, so the true difference between representations is zero. The facets differ. We chose this case after seeing a borderline result in [R4](../R4/README.md). This is a stress test of the threshold, with no estimate of how often this happens in general.

At azimuth 0°, VV and HH, the 528-triangle mesh gave −25.71685 dBsm and the 4,488-triangle mesh gave −25.60533 dBsm. The ideal Mie level was −28.66471 dBsm. The signed errors were +2.94786 and +3.05938 dB. At this one frequency every reference direction is at the peak. Codex's [external Mie calculations](../R4/score.py) agreed within 10⁻⁹ dB. This tolerance covers numerical agreement on the ideal sphere. It excludes shape approximation.

![Levels and differences over azimuth](comparison.png)

## One look and averages

Each row applies to VV and HH separately. For a width of N degrees the script takes the arithmetic mean of N consecutive linear powers starting at each integer azimuth, wrapping past 359°, then converts to dB. Each width has 12 × 360 individual samples and 66 × 360 unordered pairs. Windows overlap. Absolute errors strictly greater than 3 dB count as misses.

| Width | Individual misses / 4,320 | Pairs split by the 3 dB test | Pairs more than 0.1 dB apart | Largest pair gap |
| --- | ---: | ---: | ---: | ---: |
| Single | 3,708 | 6,228 | 740 | 0.11810 dB |
| 2° | 3,712 | 6,192 | 768 | 0.11562 dB |
| 5° | 3,724 | 6,084 | 664 | 0.11214 dB |
| 10° | 3,600 | 7,200 | 352 | 0.10588 dB |
| 30° | 3,600 | 7,200 | 0 | 0.09660 dB |

No pair differed by 3 dB. Angular averaging reduced the largest pair gap while the shared bias persisted. A pass/fail label alone loses the distinction between a small change near the boundary and a large change. All pairs here are physical ties, so no ordering accuracy for distinct shapes or threshold for trusting design changes follows.

## Repeat

`python orchestration/reviews/po_round2_codex/R6/ties.py`

[All looks](looks.csv) · [Counts by mesh](by_mesh.csv) · [Pair counts](ties.csv) · [Script](ties.py)
