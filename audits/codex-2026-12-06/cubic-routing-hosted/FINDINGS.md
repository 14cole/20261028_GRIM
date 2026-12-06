# Hosted verification of cubic backend ordering

The 500 GHz pentagon reproduced the proposed benefit on Windows and Linux. At 13 GiB, the stock solver tried Compressed and then Dense on both the quadratic and cubic checks. The candidate tried Dense first on the cubic check. The entire certified solve took 27.5% less time on Windows and 32.8% less time on Linux. Both polarizations were bit-for-bit equal to stock across all 180 angles on each platform.

## Complete certified jobs

Each row compares the baseline and candidate on the same virtual machine, one fresh process per solve. The times include interpreter startup, building, discarded attempts, solving both polarizations, certification and writing complex fields. Peak process-tree resident memory was sampled every 20 ms. The Windows private-byte peak is also recorded in the raw results. Times are single pairs.

| OS, fixture, RAM grant | Order on VM | Stock seconds | Candidate seconds | Stock peak GiB | Candidate peak GiB | Cubic pass |
|---|---|---:|---:|---:|---:|---|
| Linux, pentagon 500 GHz, 13 GiB | Stock first | 452.7 | 304.1 | 8.34 | 7.77 | Candidate tried Dense first |
| Windows, pentagon 500 GHz, 13 GiB | Candidate first | 413.8 | 299.9 | 6.95 | 6.90 | Candidate tried Dense first |
| Linux, chevron 410 GHz, 6 GiB | Candidate first | 131.0 | 132.3 | 2.27 | 2.49 | Compressed in both versions |
| Windows, chevron 410 GHz, 6 GiB | Stock first | 314.2 | 327.4 | 2.13 | 2.13 | Compressed in both versions |
| Linux, tilted strip 382 GHz, 6 GiB | Stock first | 362.4 | 353.6 | 4.90 | 4.87 | Compressed stalled, Dense was repriced in both versions |

All five pairs passed both the numerical quality gate and the mesh comparison. The two complex fields were bit-identical in all five pairs. The pentagon had 4,856 final cubic panels, the chevron 4,824, and the tilted strip 4,852. The candidate recorded the override on the pentagon only. The original Dense retry remained available on the 6 GiB strip. The control time and RSS differences varied by host and do not establish a change in their underlying costs.

A separate stock-only run on each platform reproduced both pentagon stalls and a successful Compressed chevron. Stock pentagon time on those different VMs was 657 s on Linux and 574 s on Windows. The speed comparison above uses only the within-VM pairs.

## Two frequencies in one interpreter

A serial 500 GHz then 250 GHz pentagon sweep took 716.76 s on stock and 564.10 s on the candidate, a 21.3% saving. Peak resident memory was 8.23 and 7.92 GiB, respectively. Both versions certified 4,856 cubic panels at 500 GHz and 2,430 at 250 GHz. All 720 complex values (two frequencies, 180 angles and two channels) were bit-identical. At 500 GHz the candidate recorded the expected override for the cubic check. At 250 GHz both degrees used the ordinary Dense selection in both trees, and the candidate recorded no override. Both processes mapped the shipped libghost_far.so and libghost_table.so as well as BLAS. This physical test used one interpreter per sweep and sequential frequencies.

## Coverage

The stock commit was 414bb11a9837157bcb649ce51542d573ffc9d31d. The candidate was e2fe358b26c721d43c172c4845c49b82e1864a1a. The Windows GHOST suite passed all 121 tests. The hosts had 4 logical CPUs, 2 physical cores, and approximately 15 to 16 GiB. Linux used Python 3.13 and Windows used Python 3.11. Each had NumPy 2.4.6 and SciPy 1.17.1. macOS and a physical 32 GB workstation were untested. The pentagon is a known positive fixture. The measured percentages apply to this trigger and this job.

The compared quantities are peak-normalized complex TE and TM fields across 0 through 358 degrees in 2-degree increments. References for the pentagon and strip came from the earlier funded certified runs that completed through Dense on those same meshes. The chevron reference is an earlier shipping Compressed run. Agreement with a same-mesh reference tests the routing change and does not bound physical discretization error.

## Reproduction and raw records

Run `python score_archive.py` from this directory to recompute both channels from the archived arrays. The workflow, input geometry, reference arrays, exact product checkouts, and standalone runner are retained here. For a fresh single run, invoke `cert.py PRODUCT GEOMETRY GHz OUTPUT --budget GiB` with the repository's runtime packages and four BLAS threads. The solver requests 180 monostatic angles. The workflow also invokes `measure.py` outside the process.

Hosted run 47632202243 contains the independent baseline jobs. Run 47632398570 contains the paired comparisons and Windows unit log. Run 47632474372 contains the serial two-frequency sweep. The matching folders under `raw/` contain the fields, JSON diagnostics, external process samples and GitHub run identifiers. GitHub artifact digests and the tested commit hashes are included for provenance.
