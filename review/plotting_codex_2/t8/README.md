# T8 | Does a signature survive a change of route?

[Report](report.md) · [Reference model](design.md)

![Offset and detailed CSV both mirror a point when the time convention is stored only in the amplitude description](time_sign.png)

## Reproduce

From the repository root, at the investigated revision with the review files present and requirements installed, run the following. No input files are needed. Scripts generate temporary synthetic source files locally, run generated replay scripts in isolated namespaces and dispose of them. The CLI checks use subprocesses. Window checks use offscreen Qt and fresh temporary settings.

```sh
export PYTHONPATH="$PWD:$PWD/tools/GHOST" QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
D=review/plotting_codex_2/t8
.venv/bin/python "$D/reduced.py"
.venv/bin/python "$D/window_focus.py"
.venv/bin/python "$D/chains.py"
.venv/bin/python "$D/evidence.py"
.venv/bin/python "$D/pairing.py"
.venv/bin/python "$D/cli.py"
.venv/bin/python "$D/lines.py"
.venv/bin/python "$D/window.py"
```

## Minimal cases

**Time sign.** One look, one channel, 9 and 10 GHz. The body point is x = c/(12·10⁹) m toward the radar. Store exp(−4πifx/c) with exp(−jwt) metadata. Translating to the point must cancel the phase. A coherent mean of both frequencies must then return the full amplitude. With the wrong sign the phases double. The two samples are now 120° apart and the mean magnitude halves. That predicts −6.0206 dB. At a single frequency the phase can be wrong while the level remains correct.

* `minimal.csv` moves the sign among the three fields GRIM recognizes and changes just the indicated route before translation. Gain is 20 log10 2 dB. Phase adds 30° in the stored representation. Twice splits the translation into two equal moves. The second move alone takes the wrong sign, leaving a 60° phase difference and an error of 20 log10 cos(30°) = −1.2494 dB. The two CSV routes include phase.
* `range_law.csv` uses the explicit equivalent positive range law instead of declaring the time sign. The point has R = −x. Compare the dedicated field to the same law embedded in the amplitude description. The detailed CSV control retains the range law even when embedded.
* `focus.csv` uses a 61 × 81 acquisition, ±5°, 9–11 GHz with a single point at (0.2, 0.3) m in the stated image convention. The point field equals the supplied analytic expression. In the initial test fixture I had used the body y sign for cross-range. Matching the phase coefficients to the given image coordinates corrects this to body (−0.3, −0.2, 0) m. The change leaves the inversion on both axes intact. Each row reports the magnitude peak and the nearest pixel to the intended location in dB. The very low level at that location after mirroring depends strongly on the sidelobe and pixel grid. Treat the swapped position and two-tone result as the reproducible engineering errors.
* `window_focus.csv` uses the actual Offset button and its modal numeric dialog, 6.00 dB, then the ISAR button, the native array attached to the adaptive image artist and the replayed Python figure. Indexing the screen preview as though its pooled pixels were native gives a different answer. The script reads the full array and full coordinate axes when present.

**A one-sample CLI reduction.** See `time_guard.csv`. Use a +2j field in exp(+jwt) and −2j in exp(−jwt). GRIM refuses a direct mixed-time sum. Supply the same second sample by applying 20 log10 2 dB gain to −1j. Its stored value becomes −2j as expected, but the sign disappears if declared only in the amplitude text. The sum now succeeds and cancels. Converting both to positive time first gives 16 m². The other two declaration fields still trigger the refusal after the gain.

**Sign of V.** One VH field is +1 with V up. The second represents the same field with V down, so it is −1. The physical sum has power 4 m². VV stays +1 in both. `headless.csv` records direct and CLI coherent sums (equality asserted). The first input is always a native file. The second goes through each format. The CSV case requires just one sample. The binary controls use two looks, two PIO frequencies and 37 PTM frequencies to satisfy the PTM header size. A tiny residual from converting 180° to complex phase is a numerical zero. The result history contains a basis reminder for the lost declarations. The script checks separately whether the CLI sent such a reminder to stderr.

## Stress tests

* `chains.csv` has 480 cases per file route. Each ID regenerates the random numbers from seed 802300 + ID. Three isotropic points with amplitudes 1, 0.26 and 0.11 have independent channel phases. Choose 8, 12 or 16 unique looks, a possible closing endpoint (except PTM), azimuth starting at 0 or −180°, degrees or radians per angular axis and Hz, kHz, MHz or GHz. Use random polarization permutations, both V directions, both time signs and all three locations of the sign declaration. Native and CSV cases use two elevations and four polarizations. PIO and PTM carry a single slice. CSV rows are shuffled and scale is linear or dBsm. PTM uses 65 frequencies, other routes nine. The frequency grid is exactly representable here. PIO omits a redundant closing sample. PTM uses a canonical sorted aspect grid. Both binary exporters convert the field to exp(+jwt).
* After loading, apply four to eight randomly chosen operations from the 11 in `chains.py`. Track axes and complex samples against independent calculations after each step. Regrid and coherent Decimate use direct adjacent averages. Expected values here measure the implementation of each requested operation, including its smoothing. T4 separately tests how close smoothing is to the physical field at a bin center. The recorder receives the same operation calls. Every final replay is checked for identical coordinates, samples and effective time sign against the direct chain. These checks did not drive the desktop 2,400 times.
* `lost_negative` is the first stage missing an expected negative time declaration after allowing for binary conversion. `lost_basis` reports lost declarations only if a cross-pol channel is present. The phase error column compares stored IQ with the representation required by the route. A lost declaration can be harmful later even if the immediate numerical error is zero. The deliberately balanced distribution of declarations and operations cannot estimate field prevalence.
* `failures.csv` repeats every chain with any level error above 0.1 dB. It stores the full azimuth-frequency slice containing the largest absolute level error in the chain. Choose `max_here=1` to inspect a single row per chain. Among these cases the signed errors for IDs 1185, 526 and 2187 are −1.38, −12.90 and −8.61 dB. The first loss precedes the step that reveals the amplitude error. Every failed route in this suite shares a missing negative time declaration.
* `pairing.csv` covers 768 two-point, four-channel cases with independently permuted labels, directly opposed V directions and matching time convention. Add uses matching native axes. Join and coherent-mean Stitch combine 0-based and signed sweeps including closed variants. Verify against the analytic field in the first basis. Each case also requires a mixed-time sum to refuse.
* `cli.csv` comes from 168 `run_headless.py` subprocesses on 24 random pairs (seed 290517 + ID), with one native file and one shuffled detailed CSV in randomized order, both V directions, explicit equal time convention, independent channel permutations, two elevations and 7–19 angles. Twelve pairs use folder discovery and twelve use explicit paths. Each pair tests a disjoint-band Join, coherent and incoherent sums and all four full-overlap Stitch policies. Expected outputs are indexed by channel label. Coherent sum and mean use complex values transformed into the first basis, power sum and mean use absolute squares, priority uses the chosen input, Join uses the corresponding frequency slice. The script checks all coordinates and levels, phase for complex results and its absence for power results. Separately require rejection of a conflicting default Join and a mixed-time coherent sum, and check that the JSON audit lists both inputs.
* `lines.csv` contains 1,024 independent random Python renderer checks on phase and level. They read x and y values of the actual Matplotlib artist for rectangular, polar, frequency and elevation lines.
* `window.csv` summarizes two window passes over all 13 registered plot modes plus phase. `window_looks.csv` contains 1,714 numeric checks. Use the separable response dB = 0.25 a + b + 0.5 (fGHz − 10), phase ±90°, a and b in degrees. The scaled copy adds 5 dB. Check curve levels, CDF ordered levels, whole-box linear-power mean, full Waterfall and Delta Map, RF Compare residual, peak of each Hann-weighted range profile, and the Hann-weighted overall image peak at the origin (one Composite look). ISAR checks use selected quantities, not pixel parity. CDF and Range/Frequency invoke the window's renderer methods since this toolbar exposes no corresponding buttons. All nine supported modes plus phase also run the actual recorded script. A blank replay column means the recorder cannot produce that plot.

## After the independent runs

`GRIM_Backend/docs/README.md` lines 1286–1289 name all three sign fields. Lines 1753–1769 describe PTM and PIO conjugation. Lines 1864–1873 describe missing-basis assumptions and channel matching. `GRIM_Backend/tests/test_declared_conventions.py` lines 93–114 and 354–383 exercise sign detection including the amplitude text. Lines 231–260 test CSV preservation of range laws and selected operations. The failures here involve a sign recognized originally and later discarded, plus deliberately metadata-poor round trips.
