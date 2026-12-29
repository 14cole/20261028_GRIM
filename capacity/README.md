# Item 12. Memory for bodies of revolution

**A representative 16 GiB PC can have very different size limits for different materials.** I reserved 4 GiB for the OS and other processes and used 12 GiB for admission. This is an explicit scenario assumption. Windows memory pressure, simultaneous jobs and disk availability change the result.

## Admission forecasts only

The input cylinder has equal height and diameter. The dielectric has relative permittivity 4 - 0.1i and relative permeability 1. The coated target has a metal core scaled to 90% of both outer dimensions. Each preview covers one frequency, 361 angles from 0 to 180 degrees by 0.5 degrees, certification, automatic mesh density, one worker, double precision and no disk spill. Each backend was requested separately. The table gives the sampled transition in **diameters measured in free-space wavelengths**. The lower diameter fits the forecast. The upper one exceeds 12 GiB. The final three columns describe the lower endpoint.

| Body | Backend | Fits | Exceeds | Fine elements | Mode cap | Forecast GiB |
|---|---|---:|---:|---:|---:|---:|
| Metal | Dense streaming | 28 | 28.25 | 1,694 | 109 | 11.96 |
| Dielectric | Dense streaming | 12 | 12.25 | 1,450 | 54 | 11.96 |
| Coated metal | Dense streaming | 5.5 | 5.75 | 1,277 | 31 | 11.21 |
| Metal | Compressed | 72 | 76 | 4,334 | 254 | 11.80 |
| Dielectric | Compressed | 28 | 32 | 3,370 | 109 | 10.73 |
| Coated metal | Compressed | 16 | 20 | 3,672 | 69 | 9.03 |

The estimates are reservations before quadrature, factorization and modal tail checks. These large targets were never allocated or solved. Successful execution at the endpoints remains unverified. Compressed accuracy, storage sufficiency and time to completion are open questions.

The large dense metal forecast holds 6.87 GiB in assembly, with 0.79 GiB for near operators and 0.87 GiB for linear systems. The dielectric has 5,804 unknowns per mode versus 3,390 for metal at their respective dense thresholds. Each interface carries electric and magnetic currents, and coating introduces cross-surface operators. In the compressed metal forecast at 72 wavelengths, near and junction operators account for 7.12 GiB of held assembly and the linear estimate is 2.19 GiB. Reducing tile scratch alone cannot remove that near-operator cost. Component columns overlap in the compressed preview. Use the recorded total rather than summing the columns.

## What was actually solved

A 50 mm radius metal sphere at ka = 6 (5.72561 GHz), drawn with 64 meridian chords, was solved in fresh Linux processes. Each run used one CPU, a 3 GiB process address-space cap, a 3 GiB solve ceiling, the same 361 angles and both polarizations. Both completed the base and refined meshes, all certification checks, saving the complex arrays to NPZ and reading them back exactly. There were 128 published elements and a modal cap of 18. The application file exporter and GUI were outside this measurement.

| Run | Forecast GiB | High-water RSS before solve, MiB | Process peak RSS, MiB | Largest absolute error vs Mie |
|---|---:|---:|---:|---:|
| Stock workspace | 1.991 | 85.81 | 550.52 | 0.000749 dB |
| Smaller workspaces | 0.945 | 88.75 | 202.33 | 0.000749 dB |

**Peak resident memory fell by 63.25%** in this pair of complete runs. Both results differed from the smooth-sphere field by at most 0.16359% of its peak in complex amplitude. The largest complex difference between runs was 1.16e-15 of the stock peak. The reported peaks include imports and array serialization, using Linux getrusage high-water RSS. They are single-run observations. The stock high-water mark was already visible at the first refined mode callback. That does not identify which allocation set the maximum.

The in-process prototype lowers these limits together. No checkout files or accuracy tolerances changed.

| Location under tools/GHOST/ghost_backend/bor | Stock | Prototype |
|---|---:|---:|
| streaming.py line 672, streamed tile budget | 1.0 GB | 0.064 GB |
| solver.py line 938, angular cache | 256 MiB | 16 MiB |
| solver.py line 4336, near batch bytes | 64 MB | 8 MB |
| kernels.py line 16, near kernel work bytes | 64 MB | 8 MB |

**Proposal.** Test an optional low-memory profile, starting with the tile budget alone on several body sizes. The tradeoff is extra chunks and possible recomputation. The experiment does not isolate which limit produced the saving. The separate tile control was omitted to leave the machine quiet for another benchmark. There is no speed claim, timing breakdown or evidence for a default change. The measured percentage should not be extrapolated to the cylinder thresholds.

## Verification and reproduction

The independent metal sphere expansion uses Riccati radial derivatives for electric multipoles and radial values for magnetic multipoles. Orders 20 and 32 agree to floating-point precision. At ka = 0.02, 0.01 and 0.005 the relative differences from the metal Rayleigh amplitude are 3.71e-5, 9.27e-6 and 2.32e-6. A 5% gain fault gave 0.423 dB and was rejected. Cases, limits and the reference were committed in b19788a before running GHOST.

Run from this directory in the prepared Linux environment, with the pinned checkout and `grim/tools/GHOST` on PYTHONPATH.

```sh
python compare.py
python run.py stock > stock.log
python run.py small > small.log
python compare.py > check.log
python preview.py > bounds.log
```

The first command checks the stored amplitudes. The others regenerate them and the forecasts. The preview script applies the stated caps and never assembles an operator. A local memory limit may further reduce its budget, so check `budget_GiB` in `forecasts.csv`. To reduce preview cost the compressed brackets were stopped at 4 wavelengths and the dense ones at 0.25. The raw sampled rows and bracket summary are retained. No failure threshold changed.
