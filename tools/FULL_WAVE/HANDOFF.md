# Full-wave solver review

**The large jobs fit in 32 GB. The every-look accuracy goal remains unmet.** All 38 Windows grids completed and reloaded through GRIM. The finer sweeps missed 9 of 17,376 supplied samples. At 10 GHz the finer seven-fin runs took 23 min 46 s bare and 2 h 26 min 46 s coated. The coated meshes still disagree by as much as 26.934 dB. Treat the high-frequency results as capacity measurements until independently checked.

Review `14cole/20261028_GRIM`, branch `codex/full-wave-solver`, folder `tools/FULL_WAVE`. The code and measurements are at `2fe40151f1474ba03d39f0aa163b4b07abfe2016`, based on `6312c43428a4ee664236a4b226a226a34e881754`. The next commit adds this handoff and updates `LOG.md`. The finish pass changed no solver code. No PR.

[Run records, controls and complex fields](https://github.com/14cole/20261028_GRIM/blob/2fe40151f1474ba03d39f0aa163b4b07abfe2016/tools/FULL_WAVE/results/VEHICLES.md) · [Every miss and mesh disagreement](https://github.com/14cole/20261028_GRIM/blob/2fe40151f1474ba03d39f0aa163b4b07abfe2016/tools/FULL_WAVE/results/vehicle_misses.csv) · [All warnings](https://github.com/14cole/20261028_GRIM/blob/2fe40151f1474ba03d39f0aa163b4b07abfe2016/tools/FULL_WAVE/results/vehicle_alerts.csv)

## 1. Four original vehicles

Use the drawings and numerical controls from `claude/pensive-thompson-qgtjro` at `3a24b0fa18d9957d63466f554bdc97f2c4ed7163` under `orchestration/reviews/accuracy_goal`. All four have bare controls at 1.5 and 3 GHz. The only coated controls are canards and cruise at 1.5 GHz, body only or full coverage, 1.4 + 65j Ω. Body only leaves the fins bare.

Each grid has 724 directions at elevations 0°, 10°, 20° and 30°, with nose angle 0° through 180° in 1° steps. GRIM azimuth is 90° minus nose angle. We solved VV, HH, VH and HV. The controls supply VV and HH. Count each direction and polarization separately. For a control at or above −40 dBsm, a difference over 3 dB fails. Below −40, reaching −40 or higher fails. This floor is absolute.

Both passes refine fins and tips. At 1.5 and 3 GHz respectively, initial spacing was 0.115λ and 0.154λ with grading 0.50. The fine pass used 0.085λ and 0.115λ, grading 0.425 and fine quadrature. PEC used a 0.01 magnetic share. Coated skins used separate electric and magnetic currents. No mixing of passes by look.

| Drawing and skin | GHz | Initial misses | Fine misses | Fine worst dB at or above floor |
|---|---:|---:|---:|---:|
| Canards bare | 1.5 | 3 | 0 | 2.7892 |
| Canards bare | 3 | 4 | 2 | 2.3393 |
| Codex bare | 1.5 | 0 | 0 | 0.5192 |
| Codex bare | 3 | 1 | 0 | 2.6309 |
| Cruciform bare | 1.5 | 5 | 1 | 2.6436 |
| Cruciform bare | 3 | 4 | 3 | 3.7631 |
| Cruise bare | 1.5 | 0 | 0 | 1.4553 |
| Cruise bare | 3 | 3 | 1 | 3.7161 |
| Canards body | 1.5 | 0 | 0 | 2.1040 |
| Canards full | 1.5 | 2 | 2 | 3.3433 |
| Cruise body | 1.5 | 2 | 0 | 2.2745 |
| Cruise full | 1.5 | 0 | 0 | 2.4855 |

Initially 15 samples exceeded 3 dB and 9 crossed the floor. On the finer pass 17,164 of 17,329 at or above the floor were within 1 dB (99.048%). Three exceeded 3 dB and 6 of 47 weaker samples crossed the floor. These are all nine fine misses, with levels in dBsm.

| Drawing and GHz | Nose / elevation ° | Pol | Control | Fine | Failure |
|---|---:|---|---:|---:|---|
| Canards bare 3 | 164 / 10 | HH | −42.183 | −39.122 | Floor |
| Canards bare 3 | 51 / 20 | HH | −43.144 | −39.295 | Floor |
| Cruciform bare 1.5 | 18 / 0 | HH | −40.151 | −38.229 | Floor |
| Cruciform bare 3 | 114 / 0 | HH | −42.180 | −39.522 | Floor |
| Cruciform bare 3 | 115 / 0 | HH | −38.551 | −34.788 | +3.763 dB |
| Cruciform bare 3 | 125 / 10 | HH | −40.058 | −37.248 | Floor |
| Cruise bare 3 | 42 / 0 | VV | −39.678 | −43.394 | −3.716 dB |
| Canards full 1.5 | 21 / 0 | VV | −37.440 | −34.097 | +3.343 dB |
| Canards full 1.5 | 156 / 0 | VV | −40.428 | −35.371 | Floor |

## 2. One mirror plane

I removed the +x aft fin from the 84 in canards drawing, patched the two barrel flats and mirrored the +y half in the original axes. This leaves seven fins and one mirror at y = 0. Mirroring the intact CAD changed the sampled surface by up to 0.126924 mm. Both skins use the same modified shape. Full coverage uses the impedance above.

A and B request 0.240λ and 0.208λ with survey quadrature. The same settings apply to the layer below, accounting for its shorter wavelength. These are coarser than the reference runs. **No independent controls were supplied for these pairs.** Apply the same rule with B as comparator. Differences count VV and HH first, then all four channels including VV and HH. Worst covers all channels with B at or above the floor.

| GHz and skin | CPU A/B | A seconds / MiB / GB | B seconds / MiB / GB | Differences co / all | Worst dB |
|---|---|---:|---:|---:|---:|
| 3 bare | E/E | 18.60 / 334.7 / 0.337 | 30.31 / 450.2 / 0.671 | 8 / 36 | 6.3554 |
| 6 bare | E/E | 121.66 / 1490.3 / 2.299 | 215.56 / 2148.8 / 3.340 | 10 / 50 | 12.340 |
| 10 bare | E/E | 875.00 / 5373.4 / 7.748 | 1426.30 / 7877.6 / 11.264 | 22 / 91 | 10.416 |
| 3 full | E/E | 46.65 / 544.1 / 0.578 | 75.38 / 735.8 / 0.844 | 20 / 50 | 12.443 |
| 6 full | M/M | 446.68 / 3361.1 / 2.936 | 815.85 / 5000.8 / 4.386 | 25 / 114 | 18.585 |
| 10 full | X/M | 3360.99 / 9486.4 / 13.290 | 8806.31 / 9330.0 / 26.420 | 40 / 164 | 26.934 |

Windows x64 hosted runners used four workers. E is AMD EPYC 9V74, M is AMD EPYC 7763 and X is Intel Xeon Platinum 8573C. Wall time includes meshing through field evaluation and excludes fixture creation and GRIM I/O. MiB is peak process working set. GB is peak logical scratch file size in decimal units. Allow extra free disk for variation. The two 10 GHz coated runs used different CPUs. Only the coarser coated mesh finished within an hour at 10 GHz. With B as the comparator, A had 124 differences over 3 dB and 40 floor crossings.

## 3. Physical dielectric at 3 GHz

I used GRIM’s separate `GRIM_Backend/assembly/example/rocket.stl` scaled to 100 in, with eight symmetry sectors. Both boundaries of a nominal 2 mm coating over PEC were solved explicitly with relative ε = 2.72 − 0.08j and μ = 1. Sharp miters beyond three thicknesses were beveled. Normal advance on B ranged from 0.95063 to 1.0925 times nominal thickness.

| Mesh | CPU | Currents | Seconds | Peak MiB | Scratch GB |
|---|---|---:|---:|---:|---:|
| A | E | 130,632 | 409.51 | 3888.2 | 4.879 |
| B | E | 182,364 | 732.14 | 5954.1 | 7.291 |

The meshes disagreed on 3 co-polar samples and 13 across all four channels. Twelve exceeded 3 dB and one crossed the floor. Worst was VV at nose 30°, elevation 10°, with −48.326 on A and −38.281 dBsm on B.

## Review first

Start with 10 GHz full coverage at nose 111°, elevation 10°, VH. A gives −64.012 and B −37.078 dBsm. B solved 267,912 currents with a projected residual of 0.00002431, yet the maximum sampled interior field was 0.5296 of incidence. Check cancellation, fin edges and mesh convergence before relying on these fields. Then check the adjacent cruciform HH misses and the layer bevels against independent solutions.

`results/vehicle_misses.csv` is the complete row-level appendix. Filter `test` by `review/` (24), `fine/` (9), `pairs/` (505), `layer/` (13) or `linux/` (36 repeated mesh differences). It gives both levels, signed difference, angles, polarization, reason and complex difference magnitude. Linux repeated the first bare cruise 1.5 GHz grid and both bare seven-fin 3 GHz grids with zero additional platform misses. I stopped the duplicate Linux 10 GHz coated B job after verifying Windows. No partial measurements are included.

## Install, run and reproduce

Use 64-bit Python 3.11+ on Windows x64 or Linux x86-64 with glibc 2.28+. From `tools/FULL_WAVE` in a fresh environment, the shipped native libraries need no compiler.

~~~sh
python -m pip install numpy scipy
python -m fullwave.selftest
python -m fullwave examples/box.json --plan
python -m fullwave examples/box.json
python -m checks.vehicle_report
~~~

The example writes `examples/box.grim`. The final command checks and scores the retained fields offline. Python callers can use `from fullwave import solve` followed by `solve("examples/box.facet", [1.5], [0, 45], [0], units="m").save("trial.grim")`. The complex field F is in meters at the mesh origin with exp(+jωt) and σ = 4π|F|².

To repeat the measurements in the full checkout, fetch only the pinned inputs and run the groups below. New grids and scores go to `scratch/vehicles`. Use `python -m checks.vehicles seven-all-10-B plan` to check the largest job first.

~~~sh
python -m checks.vehicles fetch
python -m checks.vehicle_runs review
python -m checks.vehicle_runs fine
python -m checks.vehicle_runs seven-pec-3-A seven-pec-3-B seven-all-3-A seven-all-3-B
python -m checks.vehicle_runs seven-pec-6-A seven-pec-6-B seven-all-6-A seven-all-6-B
python -m checks.vehicle_runs seven-pec-10-A seven-pec-10-B seven-all-10-A seven-all-10-B
python -m checks.vehicle_runs layer-3-A layer-3-B
python -m checks.vehicle_report local
~~~

Linux and [Windows](https://github.com/14cole/20261028_GRIM/actions/runs/53197482537/job/164736731172) passed 692 quick tests, 11 long tests and both native byte comparisons. The last two commands below are optional build checks.

~~~sh
python -m unittest discover -s checks -t . -p "test*.py"
python -m unittest checks.long
python -m pip install ziglang==0.13.0
python native/build.py
~~~

See `README.md` for STL, facet, Exodus and material JSON, `METHOD.md` for equations and `SUPPORT.md` for tested cases and refusals. The solver handles PEC, impedance, sheets, junctions, homogeneous dielectric and magnetic regions and explicit layers. Varying or directional bulk media remain experimental. Geometry errors, sharp edges and weak returns can escape warnings even with `--verify`. The older support tables use a peak-relative floor. Use the absolute scores above for this review.
