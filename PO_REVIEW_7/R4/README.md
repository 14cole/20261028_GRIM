# R4 · Direct sector assembly and compression of the coupling calculation

**The compressed solver matched the previous full-size calculation within 8.29 × 10⁻¹² dB on all 3,456 samples and reduced CPU time from 116.57 to 76.11 seconds relative to the same new solver without compression.**

[All signed differences](levels.csv) · [Complex field and root errors](accuracy.csv) · [Depth](depth.csv) · [Time, memory and conditioning](timing.csv) · [Sector solver](direct_sector.py) · [Compression](compress.py)

## Reproduction and scope

Run `bash PO_REVIEW_7/R4/run.sh` in the review checkout with Linux, Git, g++, the GHOST requirements, SciPy, NumPy, pandas and Matplotlib 3.7+. Verify stored data offline with `python -B PO_REVIEW_7/R4/check.py`. The pinned [external triangle kernels](../../PO_REVIEW_3/R1/prepare.sh) and GHOST modal operators are unchanged.

The reference consists of Codex's [archived Round 6 mixed fields](../../PO_REVIEW_6/R7), computed outside GRIM on the 96 × 8 inch four-fin conductor. The physical problem, nominal mesh, artificial seams and GHOST operators are identical for each matched calculation. The expected numerical difference is zero. **This tests algebra and numerical compression.** A common discretization error remains possible, particularly in the oblique 10 GHz cuts. The independent mesh changes are reported in R5.

Use azimuths 0° to 355° every 5° from +x toward +y, elevations −60°, 0° and +60° from the waterline, VV and HH. The 72 directions include four repeated 90° sectors. The previous solver calculated all of them. The new solver calculates 18, rotates the co-polar result through the remaining sectors and compares all 72 to the stored calculation. Root flux is checked over the directly solved 18. Each order limit includes positive and negative harmonics. Depth uses the previous azimuth peak at fixed grid, frequency, elevation, polarization and order limit. Differences subtract the previous result.

## What changed

1. **Direct sector assembly.** Order signed triangle edges into their four rotated copies, with contiguous first representatives. Assemble the first block row against all four copies using the external orbit kernel. A four-term Fourier sum and phase adjustment give the four sector matrices. The previous path built the complete triangle matrix before reducing it. This change reduces the initial filled array to one-quarter of the entries.
2. **Paired modal elimination.** Solve the positive order and use transpose reciprocity for the opposite order. Both signed interactions are retained. Factor the azimuthal phase out of each right-hand side before applying the inverse body block. Evaluate the smooth azimuthal Green integral by a cosine transform on half of the circle. Keep the GHOST near-singular rule for closely spaced rings. Together these changes give the direct sector column.
3. **Compression.** Keep every lower end point and all upper points within 130 mm axially of the band. For the other points, sample 48 triangle quadrature locations chosen by greatest distance in the radius and axial plane. Apply a fixed random projection to the sampled kernel columns across orders. A pivoted QR factorization selects representative rows and determines interpolation weights. Transfer the weights to the meridian basis integrals, so the full kernel table is never restored. Interpolation applies to the interaction between the band and end pieces only.

For each kernel table, 64 additional source locations in groups of eight check interpolation at all orders. The largest ratio of maximum absolute residual to maximum absolute kernel in each group was 5.63 × 10⁻¹⁴ or less. An earlier choice with 16 training locations, a shorter exact zone and only selected orders reached 1.18 × 10⁻⁸ and failed the 10⁻⁹ check. The settings used here were developed on this mesh family. The archived full-field and root comparisons are stronger checks than that sampled kernel test. Each new mesh repeats the kernel check before use.

## Results

| Grid · GHz | Band triangles / currents | Limits | Kernel rows, before → after | CPU s, direct → compressed | Peak MiB, direct → compressed | Azimuth cuts at final limit |
|---|---:|---:|---:|---:|---:|---|
| 2 · 3 | 848 / 1,304 | 16, 24 | 455 → 77 | 5.59 → 5.21 | 254 → 204 | [Levels and Δ](cuts_2_3.png) |
| 4 · 3 | 3,136 / 4,768 | 16, 24 | 915 → 122 | 31.98 → 19.89 | 1,085 → 379 | [Levels and Δ](cuts_4_3.png) |
| 4 · 5 | 3,136 / 4,768 | 16, 24 | 915 → 126 | 32.46 → 20.15 | 1,083 → 384 | [Levels and Δ](cuts_4_5.png) |
| 4 · 10 | 3,136 / 4,768 | 32, 40 | 915 → 133 | 46.55 → 30.87 | 1,564 → 478 | [Levels and Δ](cuts_4_10.png) |

The largest compressed difference occurred on grid 4, 5 GHz, 275°/+60° HH, order 24. The previous value was −43.087936100479 dBsm and compressed −43.087936100471 dBsm (+8.285 × 10⁻¹² dB, 25.438 below peak). Maximum relative L2 errors were 3.01 × 10⁻¹⁵ in complex field and 6.13 × 10⁻¹⁴ in root flux. The direct solver without compression had maximum absolute level error 6.16 × 10⁻¹² dB. The last digits can vary with compiler and linear algebra library.

No gains or losses over 3 dB for either new method. At the final limits there were 0/1,568 misses within 10 dB, 0/144 from 10 to <20 and 0/16 from 20 to <30 dB below peak. The lower limits had the same depth counts. The plots show signed differences in trillionths of a dB.

The previous four jobs used 232.55 CPU seconds but included more intermediate orders and all azimuths. For matched work, compression alone saved 34.7% CPU. Elapsed time increased on all four jobs under different contention on the shared Linux host, including 88.69 → 102.46 seconds at 10 GHz. One worker per solve. These measurements establish neither a wall-time gain nor a desktop capacity limit. The compressed projection and independent sampling cost some CPU and storage. The fourfold shortcut requires full geometric and material symmetry.
