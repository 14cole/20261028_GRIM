# Fast multipole operator against Dense

The FMM (`ghost_backend/fmm`) is the operator that Compressed uses from 1,024 unknowns. Automatic takes Dense below 6,000 unknowns and the FMM from there. This page holds the measurements behind that limit. How the FMM works is in [NUMERICAL_METHODS.md](../../NUMERICAL_METHODS.md#fast-multipole-operator).

## Whole solves

Each row is a certified run as GHOST's window makes it: quadratic elements, a check with cubic ones, both polarizations, 720 angles. The computer has four cores and 16 GB, runs Linux and did nothing else. Memory is what the solve adds to the peak of its process. The last three columns compare the FMM with Dense: time and memory as fractions of what Dense takes, and the difference of the complex fields relative to the largest one.

| Body | Unknowns | Dense | Compressed without the FMM | FMM | Time | Memory | Difference |
|---|---|---|---|---|---|---|---|
| metal body, 10 GHz | 3,564 | 16 s, 835 MiB | 33 s, 486 MiB | **20 s, 378 MiB** | 1.24 | 0.45 | 1e-12 |
| coated airfoil, 3 GHz | 4,126 | 18 s, 928 MiB | 36 s, 436 MiB | **22 s, 446 MiB** | 1.19 | 0.48 | 6e-13 |
| metal body, 14 GHz | 4,632 | 24 s, 1,291 MiB | 49 s, 634 MiB | **33 s, 505 MiB** | 1.36 | 0.39 | 1e-12 |
| coated airfoil, 4 GHz | 5,146 | 26 s, 1,332 MiB | 46 s, 526 MiB | **29 s, 502 MiB** | 1.13 | 0.38 | 9e-13 |
| metal body, 16 GHz | 5,160 | 29 s, 1,567 MiB | 58 s, 744 MiB | **34 s, 553 MiB** | 1.17 | 0.35 | 1e-12 |
| metal duct, 12 GHz | 5,646 | 33 s, 1,805 MiB | 55 s, 754 MiB | **34 s, 525 MiB** | 1.05 | 0.29 | 2e-11 |
| dielectric body, 8 GHz | 6,360 | 36 s, 1,543 MiB | 68 s, 941 MiB | **32 s, 578 MiB** | 0.89 | 0.37 | 4e-12 |
| metal body, 32 GHz | 8,712 | 81 s, 4,087 MiB | 159 s, 1,714 MiB | **76 s, 1,154 MiB** | 0.94 | 0.28 | 7e-13 |
| coated airfoil, 8 GHz | 9,088 | 64 s, 3,711 MiB | 93 s, 988 MiB | **53 s, 829 MiB** | 0.83 | 0.22 | 7e-13 |
| dielectric body, 16 GHz | 10,620 | 106 s, 4,005 MiB | 169 s, 1,747 MiB | **70 s, 1,171 MiB** | 0.66 | 0.29 | 3e-12 |
| metal duct, 32 GHz | 14,844 | 279 s, 10,976 MiB | 317 s, 2,792 MiB | **102 s, 1,239 MiB** | 0.37 | 0.11 | 6e-06, see below |
| dielectric body, 32 GHz | 17,952 | not tried | 740 s, 3,860 MiB | **197 s, 2,954 MiB** | | | 9e-12, to Compressed |

- **From about 6,000 unknowns the FMM is faster and needs less memory.** The advantage grows with size.
- Below that, the FMM takes up to 36 % longer than Dense but less than half the memory. Someone who is short of memory can choose Compressed there.
- Compressed is faster with the FMM than without it at every size measured.
- With one core the limit is in the same place. At 4,632 unknowns the FMM takes 70 s and Dense 55 s, at 6,360 unknowns 69 s and 78 s.
- **The 6e-6 of the largest duct was not an error of the FMM.** The duct is symmetric, so mirror-image sides need refinement equally, and rounding decided which of them GHOST refined. Dense and the FMM refined different ones. GHOST now refines all sides that tie. Both then have the same mesh, with 16,044 unknowns, and agree to 4e-11, which is the accuracy of GHOST's quadratic and cubic coefficients.

Without the compiled libraries, or with `GHOST_2D_FMM=0`, Compressed works as before, and Automatic keeps Dense up to 10,000 unknowns.

## Since Dense skips needless corrections

The times of Dense above are older. Dense often corrected its solutions with a second solve, even where the first was far better than needed. It now does that [only where it can matter](../../NUMERICAL_METHODS.md#dense-factorization-and-residual-storage). The same runs on Linux, on another day and a somewhat slower computer (means of two runs where there are two):

| Body | Unknowns | Dense before | Dense | FMM | FMM/Dense, time | FMM/Dense, memory |
|---|---|---|---|---|---|---|
| metal body, 10 GHz | 3,564 | 19 s | **15 s** | 21 s | 1.40 | 0.44 |
| metal body, 14 GHz | 4,632 | 27 s | **23 s** | 38 s | 1.64 | 0.40 |
| coated airfoil, 4 GHz | 5,146 | 27 s | **25 s** | 28 s | 1.12 | 0.38 |
| metal body, 16 GHz | 5,160 | 32 s | **28 s** | 36 s | 1.31 | 0.34 |
| metal body, 20 GHz | 5,832 | 40 s | **37 s** | 44 s | 1.18 | 0.33 |
| metal duct, 12 GHz | 6,096 | 47 s | **40 s** | 39 s | 0.96 | 0.24 |
| dielectric body, 8 GHz | 6,360 | 39 s | **35 s** | 34 s | 0.98 | 0.40 |
| metal body, 24 GHz | 7,128 | 60 s | **53 s** | 56 s | 1.07 | 0.31 |
| metal body, 32 GHz | 8,712 | 88 s | **73 s** | 70 s | 0.96 | 0.27 |
| coated airfoil, 8 GHz | 9,088 | 68 s | **68 s** | 53 s | 0.78 | 0.23 |
| dielectric body, 16 GHz | 10,620 | 114 s | **93 s** | 71 s | 0.76 | 0.30 |

- **The limit of Automatic stays at 6,000 unknowns.** Between 6,000 and 9,100 the FMM takes 0.78 to 1.07 times as long as Dense, with 0.23 to 0.40 times the memory. Below, Dense is faster.
- The coated airfoil gains little or nothing. It is symmetric, and Dense solves large symmetric bodies in two halves, whose solutions need the correction.

## On Windows

The same runs on one of GitHub's Windows machines, also with four cores:

| Body | Unknowns | Dense | FMM | Time | Memory | Difference |
|---|---|---|---|---|---|---|
| metal body, 10 GHz | 3,564 | 17 s, 763 MiB | **22 s, 317 MiB** | 1.31 | 0.42 | 1e-12 |
| coated airfoil, 4 GHz | 5,146 | 26 s, 1,195 MiB | **30 s, 448 MiB** | 1.12 | 0.37 | 9e-13 |
| metal body, 16 GHz | 5,160 | 32 s, 1,468 MiB | **39 s, 492 MiB** | 1.24 | 0.34 | 1e-12 |
| metal duct, 12 GHz | 5,646 | 37 s, 1,729 MiB | **41 s, 480 MiB** | 1.11 | 0.28 | 2e-11 |
| dielectric body, 8 GHz | 6,360 | 38 s, 1,475 MiB | **36 s, 462 MiB** | 0.94 | 0.31 | 4e-12 |
| coated airfoil, 8 GHz | 9,088 | 73 s, 3,275 MiB | **56 s, 839 MiB** | 0.76 | 0.26 | 7e-13 |

## Repeat it

From `tools/GHOST`, on an idle computer (about half an hour):

    python studies/fmm/compare.py
    python studies/fmm/compare.py --bodies glass:32 --solvers fmm compressed      # another quarter of an hour
    python studies/fmm/compare.py --bodies kite:14 glass:8 --solvers dense fmm --threads 1
