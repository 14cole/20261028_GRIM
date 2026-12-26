# Dense on a graphics card

**Status: a study. GHOST does not use a graphics card.** No card was at hand, so the times below are estimates. [`card.py`](card.py) measures them on a computer with an NVIDIA card.

- A card can take over what grows fastest in Dense: the factorization of the matrix and the solution for all angles. The processor still computes the matrix.
- Single precision is enough for the factorization if every solution is then corrected in double precision. In the runs below the results stay as exact as today and pass all of GHOST's checks.
- **Expected gain: Dense 1.1 to 1.5 times as fast with a small card, 1.7 to 3.4 times with a large one.** It grows with the body.
- **It pays between about 4,000 and 12,000 unknowns.** There, a card like the RTX 5080 would need about half the time of today's faster method, Dense or the FMM. At 16,000 unknowns the FMM without a card is about as fast.
- The computer still has to hold the whole matrix, so the FMM keeps its advantage in memory. The card's own memory limits the size too: about 16,000 unknowns with 8 GB, 30,000 with 24 GB.

## Why single precision

Cards for games are fast in single precision only. In double precision they do 1/64 of that: an RTX 4060 reaches [15 against 0.24 TFLOPS](https://www.techpowerup.com/gpu-specs/geforce-rtx-4060.c4107), about as much as a few processor cores. A double-precision factorization on such a card gains nothing.

The remedy is old and well tested ([LAPACK's ZCGESV](https://netlib.org/lapack/explore-html/d8/dc6/group__gesv__mixed_ga9b946b51174bbfe8754786f779fab3d4.html) does the same): factor in single precision, compute what is left over in double, solve for a correction, repeat. GHOST has had this for the processor for a while (`linear_precision('mixed')`), where it doesn't pay.

Measured with GHOST's own matrices, for 48 angles, as the largest backward error after each correction. GHOST needs 1e-13 or less, depending on the condition number:

| Body | Unknowns | Condition number | No correction | 1 | 2 | 3 |
|---|---|---|---|---|---|---|
| metal wedge, 4 GHz | 784 | 2,000 | 2e-05 | 2e-09 | 5e-14 | 4e-17 |
| metal body, 3 GHz | 2,060 | 800 | 5e-06 | 1e-09 | 9e-14 | 2e-17 |
| metal body, 6 GHz, cubic elements | 5,250 | 1,000 | 3e-05 | 1e-08 | 3e-12 | 9e-16 |
| dielectric body, 4 GHz, cubic elements | 7,524 | 10,000 | 3e-06 | 3e-10 | 4e-14 | 2e-17 |
| coated airfoil, 2 GHz | 4,330 | 8,000 | 7e-08 | 2e-13 | 5e-17 | 2e-17 |
| resistive card on a dielectric, 2 GHz | 1,069 | 4,000 | 2e-06 | 9e-11 | 4e-15 | 2e-17 |
| metal duct, 4 GHz, cubic elements | 2,694 | 80,000 | 5e-06 | 2e-09 | 7e-13 | 3e-16 |
| metal duct, 2 GHz | 924 | 100,000 | 1e-06 | 1e-10 | 2e-14 | 2e-17 |
| coated metal block, 1.5 GHz | 1,416 | 300,000 | 3e-07 | 8e-11 | 1e-13 | 3e-16 |

Here two or three corrections are enough, also with a large condition number. The largest duct below, a resonant body, needed up to six. If the corrections don't converge, GHOST factors in double precision on the processor as today.

## What to expect

`card.py --stand-in` runs GHOST with the method for the card, but lets NumPy do the card's work and counts it. The rest, which stays on the processor, is measured: computing the matrix, the incident and scattered fields and the comparison of the meshes. Certified runs, 720 angles, both polarizations, a computer with four cores and 16 GB:

| Body | Unknowns | Dense today | FMM | Rest on the processor | RTX 4060, 8 GB | RTX 5070, 12 GB | RTX 5080, 16 GB | RTX 4090, 24 GB |
|---|---|---|---|---|---|---|---|---|
| metal body, 14 GHz | 4,632 | 18 s | 31 s | 9 s | **16 s** (1.1 ×) | **13 s** (1.4 ×) | **11 s** (1.6 ×) | **11 s** (1.7 ×) |
| dielectric body, 8 GHz | 6,360 | 25 s | 29 s | 9 s | **21 s** (1.2 ×) | **15 s** (1.7 ×) | **12 s** (2.1 ×) | **11 s** (2.3 ×) |
| metal body, 32 GHz | 8,712 | 56 s | 65 s | 22 s | **48 s** (1.2 ×) | **35 s** (1.6 ×) | **29 s** (1.9 ×) | **27 s** (2.1 ×) |
| dielectric body, 16 GHz | 10,620 | 82 s | 67 s | 18 s | **54 s** (1.5 ×) | **36 s** (2.3 ×) | **28 s** (2.9 ×) | **25 s** (3.3 ×) |
| metal duct, 32 GHz | 16,044 | 259 s | 93 s | 53 s | **175 s** (1.5 ×) | **113 s** (2.3 ×) | **87 s** (3.0 ×) | **76 s** (3.4 ×) |

- The fields differ from Dense's by at most 6e-12 of the peak.
- The estimates assume 20 % of the published single-precision and 80 % of the published double-precision speed, and 10 GB/s to the card. **Most of the card's time goes into the residuals in double precision**, whose number is counted. That is why a small card gains little. The first assumption matters less: with 5 % instead of 20 %, the RTX 5080 would need 1 to 12 s more.
- With a processor of more cores, today's Dense is faster and the gain smaller.
- The card would hold one matrix at a time. In none of these runs did GHOST have to fall back to the processor.
- Published speeds: [RTX 4060](https://www.techpowerup.com/gpu-specs/geforce-rtx-4060.c4107); [RTX 5070, 5080, 4090 and 5090](https://www.storagereview.com/review/nvidia-geforce-rtx-5090-review-pushing-boundaries-with-ai-acceleration).

## What a card can't do for GHOST

- **Compute the matrix.** From here on this would take most of the time. It needs double precision and special rules for neighbouring elements, so a small card gains little and the work is large.
- **Speed up the FMM.** Its time is spread over many small steps in double precision: neighbouring elements, translations, and an inverse of blocks of all sizes. It would have to be written anew, and the memory it saves is its point.
- **Work without NVIDIA on Windows.** CuPy's packages for [AMD cards](https://pypi.org/project/cupy-rocm-7-0/) are for Linux only.

## What GHOST would need

- [CuPy](https://pypi.org/project/cupy-cuda13x/) (MIT license) as an option, with NVIDIA's libraries: a download of more than 1 GB. Without it, or without a card, GHOST would work as today.
- `CardLU` from `card.py` in the place of `RefinedLU`, about 80 lines, with an estimate of the card's memory in GHOST's choice of the method, and other limits for Automatic.
- Tests on a computer with a card. The machines that test GHOST on GitHub have none.

## Measure it

From `tools/GHOST`, on an idle Windows computer with an NVIDIA card and its driver 580 or newer. [CUDA 13 no longer supports](https://docs.nvidia.com/cuda/archive/13.4.3/cuda-features-archive/index.html) the Maxwell, Pascal and Volta cards (GTX 900 and 10 series, Tesla V100): those need `cupy-cuda12x`. CuPy goes into an environment of its own, the folder `card`, so that GRIM's stays as it is. It needs Python 3.11 or newer:

    py -m venv card
    card\Scripts\python -m pip install numpy scipy psutil "cupy-cuda13x[ctk]"
    card\Scripts\python studies/gpu/card.py

It prints the speed of the card, and then the time of each body with Dense, the FMM and the card, and how far the fields differ. That takes a quarter of an hour or less. Bodies that don't fit into the card's memory are named and skipped. If the processor has to factor after all, a line says so.

    card\Scripts\python studies/gpu/card.py --bodies kite:14      # one body only
    python studies/gpu/card.py --stand-in                         # without a card, as for the table above
    python studies/gpu/corrections.py kite:3 coated:1.5           # the table of corrections
