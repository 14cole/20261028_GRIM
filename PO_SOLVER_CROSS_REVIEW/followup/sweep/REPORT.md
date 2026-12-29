# Independent frequency decisions in shared PO ray tracing

**GRIM 91c53fe8c1774ec8b623cfed70f16566618f332d.** This experiment follows the original P4 and P7 findings. It tests the repeated-solve invariant. At a fixed frequency, geometry, angular coordinate, material table and reflection limit, a linear scattering calculation should agree whether the frequency is run alone or along with others. Independent solutions of Maxwell's equations would still be needed for physical accuracy.

## Experiment

Run `bash run.sh "$GRIM_ROOT"` from this folder with the pinned commit, GRIM dependencies, Python 3.12 and a C99 compiler named gcc. The scripts run outside the source tree. They write the benchmark records here. To rebuild the tables alone from the original .npz files with NumPy, run `python report.py`.

The test uses `GRIM_Backend/po/example/rocket.exo` in inches, either bare or with the example magnetic coating on the nose, dielectric coating on the fins and bare central body. It uses the actual input reader, material mapping, shape, mesh field routine, default reflection limit and radar-frame transformation for VV, HH and VH. No round-body replacement. The grid uses 0, 45, 60, 89, 144, 222, 270 and 310° azimuth at both 0 and 20° elevation, with 1, 3, 4, 5, 6, 7, 8, 9 and 10 GHz. The second sweep uses 60 and 222° azimuth at 0° elevation with 16 frequencies from 1 to 10 GHz inclusive.

- **single** runs the stock field routine once for each frequency on an already prepared mesh object. Each frequency rebuilds its active edges and material tables. This is the numerical baseline.
- **batch** uses the unmodified routine once for the whole group.
- **mask** shares the geometric ray trace while preserving each frequency's own split decisions. The changes are local to one in-memory instance.
- **tile** runs mask twice, splitting even and odd frequency indices and restoring original order. This tests a different frequency composition and coating work-group size.
- **fused** runs mask with the compiled phase integral from the preceding investigation on both surface and bounce terms.

For all comparisons `looks.csv` gives both levels in dBsm, signed test minus single, depth below each case's maximum over looks, frequencies and polarizations, absolute complex error in meters and flags for every difference over 3 dB. `timing.csv` and `summary.csv` provide CPU and elapsed times, peak process RSS, sample counts and maxima. The log convention is 10 log₁₀(4π|F|² + 10⁻¹⁰⁰). Timing starts after file reading, impedance interpolation and mesh preparation. It includes edge setup, table preparation, solving and basis conversion. Each mode uses a fresh single-worker process with BLAS limited to one thread. Peak RSS includes setup. These are single trials on a shared host. Changing load and matrix sizes can affect CPU and wall time. Timings cannot establish a general speed ratio.

## Why the discrepancy occurs

In `GRIM_Backend/po/calculation/mesh_estimate.py` lines 795–846, especially 831, the split criterion uses the largest wave number in a group. A higher frequency can replace a lower frequency's accepted parent footprint with its four smaller children. Each child can hit a different face, enter shadow or miss entirely. Even unchanged bounce counts do not imply identical paths or amplitudes.

`per_frequency.py` carries a Boolean set of active frequencies on each tube. For each landing it evaluates the existing bend and fan thresholds independently. The unsplit frequencies radiate and continue from the parent. Only the remaining frequencies follow children. The subsets are disjoint and their union equals the incoming set. At later reflections the same masks travel through the actual re-intersection routine, retaining the masks of surviving children. This shares geometry wherever the ancestry is identical. The script counts a mixed path every time a landing needs both representations. A value of −1 means the original solver had no such instrumentation.

In the prototype each frequency gets its own bounce count and unfinished cross section. The existing aggregate API receives the largest of each across frequencies for each look. The stock batch has only one count and unfinished share per look, so its diagnostics are copied to every frequency for display. All measurements here use the default limit. The comparisons do not validate a deep cavity with a substantial unfinished fraction.

## Results

| Sweep | Polarized samples | Stock batch >3 dB | Mask >3 dB | Singles CPU s | Stock batch CPU s | Mask CPU s | Mask + C CPU s | Mask, 2 tiles CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| grid bare | 432 | 27 | 0 | 24.68 | 3.20 | 5.05 | 2.41 | 7.44 |
| grid coat | 432 | 30 | 0 | 26.20 | 6.05 | 7.55 | 6.13 | 10.60 |
| band bare | 96 | 1 | 0 | 18.52 | 3.74 | 4.65 | 2.42 | 5.90 |
| band coat | 96 | 2 | 0 | 23.96 | 4.20 | 4.40 | 4.50 | 5.47 |

On the nine-frequency grid, the stock batch shifted 57/864 samples by more than 3 dB relative to singles. Bare metal accounted for 1 VV and 26 VH, coatings for 1 VV, 1 HH and 28 VH. The greatest shift was +24.426 dB at 7 GHz, 270/20 VH on bare metal, from −80.917 to −56.491 dBsm. The single-frequency level was 98.58 dB below the peak. Other examples include 5 GHz, 60/0 VV bare, −50.093 → −57.264 dBsm at 67.76 dB below peak and 7 GHz, 45/0 HH coated, −35.422 → −39.632 dBsm at 50.57 dB below peak.

**Mask and interleaved tile both reduced the 57 differences to zero.** Against singles, both matched all 432 uncoated values exactly. The coated maximum changes were 9.82 × 10⁻¹⁸ m and 9.95 × 10⁻¹⁴ dB. Maximum reflection counts and unfinished fractions agreed. All unfinished shares were zero. Each grid had 198 mixed landings on one shared trace and 338 on the two interleaved traces.

For this grid, mask had 4.88× and 3.47× the throughput of separate single-frequency runs for bare and coated surfaces, respectively, while costing 58% and 25% more CPU than the original batch. The C phase extension brought the bare grid 1.32× ahead of the original batch and roughly tied the coated batch. Its maximum complex discrepancy from singles was 2.60 × 10⁻¹⁵ m. **One fused result exceeded 3 dB at a numerical null.** At 8 GHz, 270/0 VH coated it changed −348.309 to −351.333 dBsm, a shift of −3.024 dB at a depth of 363.46 dB, with absolute complex difference 3.20 × 10⁻¹⁹ m or less. This is reported even though its ratio in dB is dominated by floating-point cancellation. Within 100 dB of peak the maximum fused grid change was below 3.84 × 10⁻¹³ dB.

The 16-frequency band added three differences exceeding 3 dB. At 60/0, 5.2 GHz VH the stock batch changed the bare case by +3.06 dB and the coated case by −9.02 dB, from 55.79 and 53.92 dB below peak. At the same direction the 4 GHz coated VV changed by −5.90 dB from 28.71 dB below peak. This repeats one grid observation on a different set of frequencies.

**Across the four trials the stock batch had 60/1,056 changes exceeding 3 dB. Mask and tile each had zero.** Their maximum discrepancies were 1.43 × 10⁻¹³ and 9.95 × 10⁻¹⁴ dB or less, respectively. There are overlapping samples between the two schedules. The counts describe trial outputs, without an assumption of statistical independence. Mask gave 3.47–5.45× the throughput of independent singles. This compares against a relatively expensive numerical baseline. Versus the stock batch it increased CPU time by 5–58%. The highest observed process RSS among the 20 trials was 207.75 MiB. All counts and unfinished fractions agreed with the singles.

See `over3.csv` for all strict exceedances and `checks.py` to validate the level, depth and count columns.

## Implementation limits

The prototype uses a dense mask and explicitly limits tiles to 16 columns. Multiple descendants can coexist if their active frequencies differ. The original coated launch size still scales with frequency count at line 800. Different summation groupings can introduce rounding differences. Wedge tables at `coated_skin.py` lines 186–224 and the edge assembly at `mesh_estimate.py` lines 1051–1077 also depend on the set of contributing edges. In particular, changing which wedge angles are active can change a table's interpolation grid above 40 angles. The observed agreement cannot guarantee invariance for every surface, material class or numerical backend.

For production, represent active frequencies as intervals in sorted frequency order where possible. With fixed bend and fan, splitting occurs above a threshold, so both accepted and split subsets of an incoming interval are themselves intervals. Bound path memory and material table size together. Retain per-frequency diagnostics and cancellation checks, use stable ordering when reducing contributions, and test frequency-dependent rounded edges and deep cavities explicitly. The optional C kernel assumes equal-length contiguous real phase arrays and double complex output. The wrapper validates shape and converts inputs. Never set global method replacements in a threaded UI.

## Effect on earlier physical benchmarks

I also paired the previous investigation's independently computed 3D EFIE reference with its recorded stock single-frequency and grouped (1, 3, 5 and 10 GHz) fields. Across four fins, two wings and recessed tail cases at 1 and 3 GHz, 819 VV/HH samples passed the original reference refinement screen of 0.5 dB. The count of differences greater than 3 dB from that reference was **441/819 in both schedules**. The largest grouping change in those co-polar samples was 1.60 dB. This comparison uses two existing stock calculations. It does not re-evaluate the mask on these shapes. It shows why a consistency fix alone should not be counted as resolving the absolute accuracy problem.

The full records including VH and the excluded samples are in `prior.csv`. The optional command `python prior.py "$ORIGINAL_CORE"` takes the earlier investigation's core folder, specifically `absolute.csv` and `modes.csv`, and rebuilds this table. Its source is the original handoff commit `5b99786311f4ebde3b1c8f2c1b414ff75a97ec61` in the review directory. The prior reference is an independently written, sphere-checked PEC integral-equation calculation. Its last mesh movement is an empirical measure, without a rigorous error bound.
