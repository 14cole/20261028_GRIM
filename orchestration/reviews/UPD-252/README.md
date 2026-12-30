# UPD-252: GHOST 2-D, the drawn mesh is the default, and it is the same with and without a gap

GHOST session, commits `aeba7ea2` and `4eca4df9`. Reviewed on 2026-12-30.

**Result: right, and it does what the owner asked for.** The owner wants a fixed mesh as the default, because the difference of two runs needs the same mesh in both, and meant by it that the drawn points stay and the pieces between them follow the panels per wavelength.

## What is new

- **2-D monostatic runs start with "Fixed, not checked"**, cubic elements and local material sizing, in the window and in the two batch scripts. Automatic is one choice away and is remembered once chosen. Bistatic runs and round bodies (BoR) start as before.
- **A filled gap no longer changes the mesh of the other sides.**
- The Solver page starts once with fresh entries.

## Checked

| What | Result |
| --- | --- |
| [`in_window.py`](in_window.py) `entries`: first start, entries of the version before, next start, the other kinds of runs | as described |
| `in_window.py examples`: every example drawing opened and run at 1 GHz without touching a mesh setting, then with Automatic | 15 solved, at most 0.26% of the peak apart. The two with a thin dielectric layer stop with "Thin dielectric layers need the polynomial order P1 (linear)." |
| [`examples_fine.py`](examples_fine.py): the examples at 1 and 3 GHz against finer cubic meshes | largest error 0.45% of the peak (Automatic 0.31%, the linear fixed mesh before 0.57%) |
| [`default_bodies.py`](default_bodies.py): 100 random bodies of four seeds, up to 2.5 times as large in the last | largest error 0.22% of the peak (Automatic 0.09%), within 30 dB of the peak at most 0.02 dB. Refused by both: 2 |
| [`same_mesh.py`](same_mesh.py): 223 random bodies with and without a feature on one side, is the mesh of the other sides the same? | another mesh in 10, with the rule before in 79. What is left is the short piece right beside the feature. No drawn point is lost |
| A batch run with the scripts' new defaults | four drawings solved, the same numbers as solving them directly with these settings, and within 0.002% of the peak of a mesh twice as fine |

**The difference of two runs**, a panel with a gap, groove or step less the panel without it ([`differences.py`](differences.py)), against finer cubic meshes, within 20 dB of the difference's peak:

- 57 random panels of two seeds: 90% within 0.08 dB, the worst 0.49 dB off (Automatic 0.05 and 0.39 dB). Two more were left out, because their fine meshes don't agree well enough. One of them, a filled V groove 108 dB below its panel, is 3.9 dB off (Automatic 0.9 dB), with the fine meshes 1.0 dB apart.
- Very narrow or shallow filled gaps in wide panels, HH. These were the cases in which Automatic failed:

| Panel, gap, frequency | Below the panel | Automatic | New default |
| --- | --- | --- | --- |
| 180 x 64 mm, 1 x 22 mm, 1 GHz | 90 dB | 0.40 dB | 0.09 dB |
| 620 x 95 mm, 0.5 x 10 mm, 2.97 GHz | 102 dB | 4.8 dB | 0.35 dB |
| 620 x 95 mm, 3 x 14 mm, 2.97 GHz | 71 dB | 0.04 dB | 0.02 dB |
| 1115 x 152 mm, 0.5 x 1 mm, 3.02 GHz | 106 dB | 7.1 dB | 0.11 dB |
| the same in VV | 82 dB | 8.1 dB | 0.00 dB |
| 620 x 95 mm, 0.1 x 4 mm, 3 GHz | 129 dB | 17 dB | 1.9 dB |

In the last case the fine meshes themselves are 2.8 dB apart.

**Time and memory** ([`large_body.py`](large_body.py), a metal panel of 1115 x 152 mm, one frequency, 37 looks, two threads):

| Frequency | New default | Automatic | New default with 10 panels per wavelength |
| --- | --- | --- | --- |
| 5 GHz | 4.8 s, 0.47 GB | 2.2 s, 0.17 GB | |
| 10 GHz | 11 s, 1.4 GB | 5.7 s, 0.28 GB | 4.5 s, 0.47 GB |
| 14 GHz | 11 s, 0.35 GB | 7.3 s, 0.39 GB | 6.8 s, 0.77 GB |

All agree within 0.003% of the peak. At 14 GHz the new default has more than 6,000 unknowns and takes the fast multipole method by itself. Small bodies take about half of Automatic's time.

Complete tests on `main` with this update, UPD-254 and UPD-255: Linux 123 of 123 files; Windows (Python 3.11.9) 109 of 109 test files, 14 of 14 probes, GHOST's folder alone 320 tests, 3,673 random actions without an error; 2,274 random actions on the GHOST tab on Linux without an error. One new test of UPD-255 failed on Windows at first; its correction ran there on its own. The changed test of small bodies passes on Python 3.13 too.

## What stays

- **A run in the window no longer checks its mesh by itself.** The status says "mesh not checked". For a new kind of body, solve it once with Automatic or with "Fixed, compared with a finer mesh".
- A thin dielectric layer (TYPE 1) needs P1, chosen by hand. Automatic takes it by itself.
- Large bodies take two to three times as long as in Automatic, and more memory below 6,000 unknowns.

## Start

    OPENBLAS_NUM_THREADS=1 python -W ignore differences.py CHECKOUT random 12 420
    OPENBLAS_NUM_THREADS=1 python -W ignore differences.py CHECKOUT cases A 2.97 C 2.97 E 3 D 3.02
    OPENBLAS_NUM_THREADS=1 python -W ignore default_bodies.py CHECKOUT 201 0 40 300 order=3
    OPENBLAS_NUM_THREADS=2 python -W ignore large_body.py CHECKOUT D 5 10 14
    OPENBLAS_NUM_THREADS=1 python -W ignore in_window.py CHECKOUT examples 1
