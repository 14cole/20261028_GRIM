# Reproducing the 3-D comparison

## Three levels of verification

1. **Check the arithmetic.** From the repository root, run `python reviews/assembly-3d/replay.py`. This checks the build log maximum and reaggregates the all-look comparisons from the 450 geometry rows. It then recomputes five predictions on three meshes from complex samples using just the standard library. This checks consistency of the recorded data. It cannot independently verify the electromagnetic reference.
2. **Repeat the Assembly builds.** With repository dependencies installed, add `--build`. The test sends only the specified background and installed differences through GRIM. Each of the 15 builds uses one angle, one frequency and all three channels. It checks the new readback and the stored readback against the prescribed sum to within 10⁻¹² m. Six single-look replays produced a body-similarity warning on the reviewed revision, for the 300 MHz and 1,500 MHz examples. Those warnings were absent in the original 548 builds. The input samples are identical but the angular context is different. The warnings did not change the numerical result.
3. **Recompute the reference.** Follow the commands below to solve for the currents from the geometries. For an independent challenge, try another formulation or a finer mesh. A direct fourth-mesh evaluation isolates the major failure from the periodic resampling step.

### Short replay targets

| MHz | Method and vehicle | Azimuth | Elevation | Channel | Fine error dB | Mesh decision |
| ---: | --- | ---: | ---: | --- | ---: | --- |
| 150 | Plain-body aft correction on swept tail, tapered aft | 45° | 15° | HH | +0.02523 | Pass |
| 300 | Separate wing and tail panels, flat base | 58° | 30° | VV | −26.49514 | Miss |
| 750 | Transferred corrections, near-tail and straight aft | 15° | 0° | HH | +7.23123 | Miss |
| 750 | Matched corrections on the same vehicle | 15° | 0° | HH | +0.00164 | Pass |
| 1,500 | Matched corrections, forward and straight aft | 205° | 15° | VV | −27.23586 | Unresolved |

In [examples.json](results/examples.json), each input list starts with the baseline followed by ordered with/without pairs. Each stored vector contains VV, HH and VH, with each channel represented as [real, imaginary] in meters. The three grids are in increasing resolution order. The joint solution enters the comparison only after assembly.

## Physics and numerical controls

The reference uses the electric field integral equation with triangular RWG basis functions and complex symmetric testing. It solves the complete connected conducting surface in a homogeneous exterior. The implementation is independent of GRIM. Both the independent component calculations and the joint calculation use the same code, so common numerical errors may cancel. The stability screen cannot detect every shared bias or internal resonance.

- [Geometry](scripts/solid.py) and [slender geometry](scripts/thin.py) use meters. The nose points along +x. Azimuth turns toward +y. Elevation is measured above xy. The side recess faces +y. Its 120 × 62.1 mm entrance is 75 mm deep at x = −0.36 to −0.24 m or +0.48 to +0.60 m. The aft recess is 180 mm deep with a 75 mm entrance circumradius. It is straight or tapers to 45 mm. No flow, plume, engine hardware, coatings or dielectric parts were included.
- [Matrix integration](scripts/galerkin.cpp) extracts the static singularity. [Current solution](scripts/mom.py) uses a shared block factorization followed by separate Schur complements. Every solved vehicle retains its own active basis functions. The time convention is exp(+iωt). For d pointing toward the radar, the incident phase is exp(+ik d·r), and the outgoing kernel is exp(−ikR)/R.
- [Sphere series](scripts/sphere.py) and [calibration](checks/calibration.txt) give a maximum co-polarized magnitude discrepancy of 0.074 dB rounded on the 1,280-face sphere for ka = 0.4, 1 and 1.3. [Rocket controls](checks/controls.txt) compare a direct solve, translation, Fourier evaluation and integrated power. Additional quadrature checks cover [a slender winged vehicle](checks/thincheck.txt) and [a 1.5 GHz example](checks/highcheck.txt). These checks apply to the specific test cases.
- Direct elevations are 0°, 15° and 30°. There are 90 direct azimuths at the lower three frequencies, 144 at 750 MHz and 180 at 1.5 GHz. The complex periodic fields are Fourier resampled to integer azimuths 0 through 359. The 1,458,000 samples in 4,050 cuts include correlated predictions, interpolated samples and excluded symmetry zeros.
- The primary lower bands and the slender family use mesh levels 0, 0.5 and 1. The upper frequencies use levels 0.5, 1 and 1.5 on the plain and winged primary bodies only. The fourth control uses level 1.5 directly at selected azimuths at 300 MHz and 30° elevation.

## How to score a sample

Use [assess.py](scripts/assess.py) and [examine.py](scripts/examine.py). Symmetry removes horizon VH and the VH looks at 0° and 180° azimuth when there is no side opening. Retain all other looks for the principal comparison.

- Require all three meshes on the same side of the absolute 3 dB limit. A value exactly at the limit fails the margin check below.
- For each of the predicted and reference levels in dBsm, require at most 1 dB difference from the first to last grid and at most 0.5 dB from the middle to last.
- Require the absolute distance of the last error magnitude from 3 dB to exceed the sum of both absolute last-step changes. Otherwise mark the result unresolved.
- Codes are 1 for supported pass, −1 for supported miss, 0 for unresolved and 2 for symmetry zero. A 10⁻²⁰ m floor protects logarithms. No engineering signal floor was assumed.

In [common.csv](results/common.csv), gate 999 includes all eligible looks. Other gates are distances in dB below each joint reference cut peak. The word `both` pools alternative positions or aft geometries. It never denotes two simultaneous side openings. In [by_geometry.csv](results/by_geometry.csv), `main` denotes the lower three bands, `upper` is 750 MHz, `high` is 1.5 GHz and `thin` is the slender family. A blank worst-supported-miss field means no such miss was supported.

## Fresh numerical run

Use a clean copy of this folder outside the checkout. The scripts write derived outputs beside their inputs and skip some cached solves. Start with a fresh directory for each independent reproduction. The tested environment used Linux, Python 3.11.18, GCC 12.2, one BLAS thread per process and 16 GiB RAM. Use Linux or WSL for the C++ reproducibility scripts. Native Windows was not tested. Dense solves can use several GB. The entire run may take tens of minutes or longer.

From the repository root with Python 3.11 in an activated environment, run the following in Bash.

```bash
set -e
export GRIM="$PWD"
export PYTHONPATH="$GRIM:$GRIM/tools/GHOST"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
python -m pip install -r "$GRIM/requirements.txt"
study=$(mktemp -d)
cp -R "$GRIM/reviews/assembly-3d/." "$study/"
cd "$study"
mkdir -p data checks results
g++ -std=c++17 -O3 -march=native -shared -fPIC scripts/galerkin.cpp -o scripts/galerkin.so
python scripts/solid.py
python scripts/thin.py
python scripts/sphere.py
python scripts/calibrate.py
python scripts/controls.py
python scripts/thincheck.py
```

For V1 alone use the following direct-angle control. It also supplies the last two entries in the full build log.

```bash
python scripts/fourth.py base
python scripts/fourth.py joint
python scripts/fourth.py compare > checks/fourth_compare.log
grep 'single_wing_none_flat,58.0,30,VV' results/fourth.csv
```

For the complete comparison continue in the same directory. Keep the fourth control log from the previous block.

```bash
for f in .15 .30 .45; do python scripts/batch.py "$f" 0,0.5,1; done
python scripts/singles.py .15,.30,.45 0,0.5,1
python scripts/extension.py none wing
python scripts/high.py none wing
python scripts/highcheck.py
python scripts/secondary.py runthin .15 .30 .45
for j in 0 1 2; do
  level=$(python -c "print($j/2)")
  for job in body singles; do
    python scripts/study.py "$level" "$job" > "checks/bridge${j}_${job}.jsonl"
  done
  for job in thin upper high; do
    python scripts/secondary.py "$job" "$j" > "checks/bridge${j}_${job}.jsonl"
  done
done
for job in body singles thin upper high; do python scripts/assess.py "$job"; done
python scripts/summarize.py
python scripts/context_report.py
python scripts/extract.py
python scripts/render.py
python replay.py
```

Open `GRIM-3D-Validation.html` locally for the angle explorer. Join `results/angles.csv` to `results/cut_index.csv` by `cut_id`. The large raw arrays and generated HTML are omitted from Git. Report full-precision discrepancies near thresholds, including changes caused by a different math library. The recorded peak residual in the short replay is specific to the original run. Compare changes in the complex fields and decisions before drawing physical conclusions.
