# Do two conductors with the same panel density favor the same backend?

Keep the shipping selector. Two conductors with identical mean panel density, frequency, CPU grant, angle count and 6,000 unknowns had opposite fastest backends on the same machine. At 80 panels per wavelength, Compressed took 27.9% less time on an asymmetric pentagon. On a seven-tine comb, Dense took 13.5% less time. Compressed used less memory on both. A blanket 6,000-unknown routing rule or a rule based only on panel density would choose the slower backend for one of these two inputs.

## Prespecified comparison

Each geometry had exactly 6,000 fixed linear PEC panels at 12 GHz. Every job solved TE and TM for the same 180 monostatic incidences, spaced by 2° over the full circle. The two shapes were scaled to the same perimeter, 300 wavelengths at 20 panels per wavelength (PPW) or 75 wavelengths at 80 PPW. A 28-edge conducting comb has seven tines and six open slots. The second conductor is an asymmetric five-edge convex polygon. Dense and Compressed each received two physical cores, one logical processor per core, and the same explicit two-thread BLAS and assembly settings. All three native assembly libraries loaded. The job verified the selected backend and quality gate and saved both complex fields in its scratch directory.

Each cell below has two fresh processes per backend. Their order reversed between rounds. Elapsed time starts before launching Python and ends after writing fields and solver metadata. Peak RSS is Linux's per-process high-water mark. The ratios use complete-job wall time for Compressed divided by Dense. The field check was the maximum complex difference over all four pairings of Dense and Compressed repeats and all 180 angles, divided by the respective Dense polarization's peak. The plan called for opposite winners on the two shapes, both rounds by at least 10%, before claiming that shape alone reverses the decision at one density. The study addresses agreement between backends on one mesh. It did not measure the field error against a mesh-independent reference. [Plan](PLAN.md)

## First two runners

| Mean PPW / host | Shape | Dense wall, s | Compressed wall, s | Compressed/Dense by round | Dense / Compressed median peak RSS, MiB | Max TE / TM field difference |
|---|---|---|---|---|---|---|
| 20 / Intel | Pentagon | 23.39–23.90 | 26.52–26.61 | 1.110, 1.138 | 1,948 / 732 | 2.1e-13 / 1.7e-13 |
| 20 / Intel | Comb | 23.44–23.50 | 29.13–29.42 | 1.243, 1.252 | 1,949 / 979 | 9.1e-13 / 5.7e-13 |
| 80 / AMD | Pentagon | 36.83–37.63 | 23.80–24.25 | 0.645, 0.646 | 1,958 / 560 | 2.7e-13 / 1.5e-13 |
| 80 / AMD | Comb | 37.16–37.32 | 36.84–36.99 | 0.991, 0.991 | 1,959 / 834 | 1.8e-12 / 4.8e-13 |

At equal density and on the same host, Dense took almost the same time on either geometry (median difference below 0.8% at each density). The comb took 10.2% longer than the pentagon with Compressed at 20 PPW and 53.6% longer at 80 PPW. At 80 PPW, Compressed saved 35.5% of the pentagon's median wall time and 0.9% of the comb's on the same runner. At 20 PPW, the extra time for Compressed was 12.4% on the pentagon and 24.7% on the comb. The first Intel pair was 11.0% slower for Compressed, equivalent to 9.9% less time for Dense. The conclusion is insensitive to which denominator is used because the two shapes never had opposite winners in these initial runs. All 16 jobs passed the fixed-mesh gate; the largest relative linear residual was 3.3e-14. The 20 PPW runner exposed two Intel Xeon 6975P-C cores, while the 80 PPW runner exposed two AMD EPYC 7763 cores. Each shape comparison is matched on CPU. An across-density comparison from just these two machines would conflate CPU and density. [20 PPW records](results/20-ppw.json) · [80 PPW records](results/80-ppw.json)

## Same-VM crossover

The two initial CPU models differed, so we ran the same four cells on one additional Intel Xeon 6975P-C VM with the same two-core affinity. We ran 80 PPW first, then 20 PPW. The fixtures, job sequence within each density and scoring thresholds were unchanged. This control was added after viewing the initial results. All 16 new surveys passed. The largest field difference across all 32 surveys was 1.81e-12 and the largest solver residual was 3.27e-14.

| Mean PPW | Shape | Dense wall, s | Compressed wall, s | Compressed/Dense by round | Dense / Compressed median peak RSS, MiB | Max TE / TM field difference |
|---|---|---|---|---|---|---|
| 20 | Pentagon | 23.44–23.66 | 26.87–27.32 | 1.136, 1.166 | 1,948 / 730 | 2.1e-13 / 1.7e-13 |
| 20 | Comb | 23.60–23.80 | 29.57–29.88 | 1.266, 1.243 | 1,950 / 981 | 9.1e-13 / 5.7e-13 |
| 80 | Pentagon | 22.69–23.40 | 16.44–16.79 | 0.703, 0.740 | 1,947 / 570 | 2.7e-13 / 1.5e-13 |
| 80 | Comb | 22.28–22.39 | 25.73–25.91 | 1.155, 1.157 | 1,948 / 837 | 1.8e-12 / 4.8e-13 |

At 80 PPW, both repetitions exceed the planned 10% opposite-winner threshold. Charging complete jobs, the faster backend saved a median 6.43 s on the pentagon and 3.48 s on the comb. Compressed saved 70.7% and 57.0% of peak RAM, respectively. At 20 PPW on this same CPU, Compressed took 15.0% longer on the pentagon and 25.4% longer on the comb. Changing electrical size therefore reversed the pentagon's winner on this host. The 80 PPW comb was essentially tied on the separate AMD runner, another reason to avoid treating the measured times as a universal cutoff. [Same-CPU 20 PPW records](results/crossover-20-ppw.json) · [Same-CPU 80 PPW records](results/crossover-80-ppw.json)

## What the geometry controls establish

Within each density, both shapes have the same perimeter, physical frequency and unknown count. The mean PPW agrees to floating-point precision. Integer panel counts on short edges put 56 of the comb's 6,000 panels outside ±2% of the requested local PPW. All pentagon panels are within 1%. At 20 PPW, the pentagon spans approximately 127 × 52 wavelengths and the comb 9.1 × 25.6. At 80 PPW, those bounding boxes scale to a quarter of each dimension. Perimeter matching does not match footprint or local interactions.

The narrowest comb slot stays 6.56 mean panel lengths across, with a width of 8.20 mm (0.328 wavelengths) at 20 PPW and 2.05 mm (0.082 wavelengths) at 80 PPW. Counting the overlapping straight portions of each slot's two facing walls, these walls account for 72.3% of the perimeter. At 20 PPW, 48.5% of the perimeter belongs to walls facing across less than half a wavelength. At 80 PPW, all 72.3% does. The comb's condition estimates are about 23,085 and 8,055 respectively, compared with 690 and 327 for the pentagon. These quantities describe plausible differences among the operators. The experiment did not measure block ranks or vary gap width independently. [Fixture generator](fixtures.py)

## Reproduction

Linux requires at least two exposed physical cores and enough RAM for a measured peak of approximately 2 GiB in one process plus system headroom. The first run used the product tree at de73b2b and the measurement scripts pinned at cecc505. Run each density consecutively without another simultaneous benchmark. The output directories contain the literal geometry, all complex fields, per-process JSON and the scored summary.

```sh
git fetch origin codex/ghost-matched-conductor-ppw-2026-12-03
git switch --detach cecc505
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
study=audits/codex-2026-12-03/matched-conductor-ppw
python "$study/measure.py" . /tmp/ghost-ppw80 --ppw 80
python "$study/measure.py" . /tmp/ghost-ppw20 --ppw 20
```

The branch tracks the scalar summaries; the reproduction scripts write the full generated angular arrays locally. Windows, physical 32 GiB desktops, higher CPU grants, dielectrics, higher-order bases, Automatic mesh search and frequency sweeps were outside this experiment. [Initial benchmark workflow](https://github.com/14cole/20261028_GRIM/actions/runs/46999738575) · [Same-VM crossover](https://github.com/14cole/20261028_GRIM/actions/runs/47000978224)
