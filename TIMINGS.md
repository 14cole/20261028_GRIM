# Matched solver runs

48 fresh Linux processes, one thread, three orderings per case. Medians with full ranges. Wall time includes assembly, any recovery, condition estimation, both channels and all 361 directions. Audit instruments were absent from timing. Every field digest is compared to a separate same-mesh audited run. An H result uses hierarchical compression. Tile results include an abandoned hierarchical attempt in wall time. Phase timers can overlap. Operator storage is the sum of retained bytes. Queries are in millions of coefficient positions as reported by the final factors, counting a shared hierarchical query once. Tiled counts may omit rejected assembly work. A zero tile rank in metadata is marked unavailable.

* stock-none is the ordinary solve. repair-none and columns-none add the extra check to it.
* local is the same deliberately hidden list error across three arms. fallback-local uses the row probe and tiles. repair-local uses the row probe and replaces both partner lists. columns-local uses the column check and confirms with complete rows before replacement.
* stockhit is an induced error visible to the original holdout. stock-stockhit follows existing fallback. repair-stockhit uses the paired replacement without additional screening after the original rejection.
* Worst BE is the larger of the independently computed physical and equilibrated backward errors. Field misses count columns above 1e−10 of the dense channel peak. Keep both numerical and resource costs in the interpretation.

## Lobed inclusion, 1,296 unknowns

| Arm | Route | Wall s | Peak MiB | Assembly s | Factor s | Stored MiB | Queries M | H rank VV/HH | Inverse rank | Worst BE | Field misses |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock-none | H | 4.54 (4.49–4.65) | 200.1 (199.2–200.8) | 2.71 | 0.31 | 47.52 | 1.702 | 39/39 | 78 | 3.05e-12 | 34 |
| repair-none | H | 4.73 (4.59–4.93) | 200.6 (200.6–201.0) | 2.95 | 0.32 | 47.52 | 1.713 | 39/39 | 78 | 3.05e-12 | 34 |
| columns-none | H | 4.70 (4.67–4.94) | 200.0 (199.5–200.6) | 2.88 | 0.32 | 47.52 | 1.713 | 39/39 | 78 | 3.05e-12 | 34 |
| fallback-local | tiles | 8.08 (7.87–8.42) | 183.7 (180.3–184.6) | 5.86 | 0.47 | 50.63 | 8.464 | n/a | 85 | 1.7e-15 | 0 |
| repair-local | H | 6.45 (6.41–6.55) | 201.7 (201.7–202.4) | 4.67 | 0.31 | 49.93 | 2.040 | 38/37 | 78 | 2.98e-12 | 28 |
| columns-local | H | 6.64 (6.48–6.67) | 202.2 (201.5–203.3) | 4.78 | 0.30 | 49.93 | 2.050 | 38/37 | 78 | 2.98e-12 | 28 |
| stock-stockhit | tiles | 7.88 (7.85–7.99) | 183.7 (178.7–183.8) | 5.60 | 0.49 | 50.63 | 8.443 | n/a | 85 | 1.7e-15 | 0 |
| repair-stockhit | H | 6.34 (6.19–6.45) | 202.6 (202.2–202.9) | 4.53 | 0.31 | 49.93 | 2.030 | 38/37 | 78 | 2.98e-12 | 28 |

* repair-none vs stock-none changed median time by +4.1% and peak by +0.3%.
* columns-none vs stock-none changed median time by +3.6% and peak by +0.0%.
* repair-local vs fallback-local changed median time by -20.2% and peak by +9.8%.
* columns-local vs fallback-local changed median time by -17.9% and peak by +10.1%.
* repair-stockhit vs stock-stockhit changed median time by -19.5% and peak by +10.3%.

## Two separated bodies, 1,168 unknowns

| Arm | Route | Wall s | Peak MiB | Assembly s | Factor s | Stored MiB | Queries M | H rank VV/HH | Inverse rank | Worst BE | Field misses |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock-none | H | 3.57 (3.56–3.77) | 175.2 (175.2–175.7) | 2.17 | 0.20 | 30.34 | 1.178 | 22/22 | 43 | 1.23e-14 | 0 |
| repair-none | H | 3.84 (3.63–4.05) | 175.1 (172.8–175.2) | 2.42 | 0.18 | 30.34 | 1.187 | 22/22 | 43 | 1.23e-14 | 0 |
| columns-none | H | 3.82 (3.74–3.83) | 175.5 (173.7–175.8) | 2.37 | 0.18 | 30.34 | 1.187 | 22/22 | 43 | 1.23e-14 | 0 |
| fallback-local | tiles | 6.45 (6.43–6.51) | 166.7 (164.4–167.7) | 4.70 | 0.25 | 41.35 | 6.467 | n/a | 45 | 1.56e-14 | 0 |
| repair-local | H | 5.74 (5.67–5.85) | 179.6 (179.0–180.6) | 4.16 | 0.21 | 35.56 | 1.582 | 19/19 | 43 | 2.08e-15 | 0 |
| columns-local | H | 5.32 (5.19–5.46) | 180.0 (179.7–180.0) | 3.90 | 0.18 | 35.56 | 1.591 | 19/19 | 43 | 2.08e-15 | 0 |
| stock-stockhit | tiles | 6.23 (6.03–6.61) | 167.6 (165.5–167.9) | 4.34 | 0.26 | 41.35 | 6.449 | n/a | 45 | 1.56e-14 | 0 |
| repair-stockhit | H | 5.22 (5.17–5.31) | 180.1 (178.2–180.3) | 3.82 | 0.18 | 35.56 | 1.573 | 19/19 | 43 | 2.08e-15 | 0 |

* repair-none vs stock-none changed median time by +7.6% and peak by -0.1%.
* columns-none vs stock-none changed median time by +7.0% and peak by +0.1%.
* repair-local vs fallback-local changed median time by -11.0% and peak by +7.7%.
* columns-local vs fallback-local changed median time by -17.6% and peak by +8.0%.
* repair-stockhit vs stock-stockhit changed median time by -16.2% and peak by +7.5%.

These comparisons measure specific injected events. An incident rate and the joint cost of detection, rejection and unsuccessful repair are needed to estimate total throughput on a general sweep. Three repetitions on one host cannot establish small speed differences.
