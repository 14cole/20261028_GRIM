# Impedance boundary behind a material shell

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota. One native worker and one BLAS thread at reduced priority. The host also ran a larger solve, affecting wall seconds. CPU seconds include meshing and field evaluation. Peak RSS is cumulative within each batch. The reduced run uses a minimum target of 320 with standard integration. The others use the automatic settings. The surface-wave target can produce the same mesh in both reduced and standard runs.

The impedance boundary has radius 0.06 m. The outer radius is 0.1 m. Use the radial solution in [embedded.py](../checks/embedded.py), initialized with the impedance TE and TM conditions on the conductor. The analytic sphere has zero cross-polar return. The reference co-polar field is independent of direction. All co-polar samples are therefore in the scored band. Each row uses VV and HH at 18 azimuths, from 12° to 182° in steps of 10°, at elevations −15°, 0° and 15°. Report the largest absolute cross-polar field in meters.

| Case | GHz | Relative ε | Relative μ | Wall Ω | Exact co-polar F, m |
|:---|---:|:---|:---|:---|:---|
| ordinary | 0.53 | (1.7-0.03j) | 1.1 | (80+30j) | 0.03825084-0.03134768j |
| inductive | 0.68 | (2.35-0.08j) | (1.15-0.04j) | 270j | -0.1017719+0.0564611j |
| capacitive | 1.12 | (2.35-0.08j) | (1.15-0.04j) | (-0-135j) | 0.01141515+0.02307213j |
| absorber | 0.7 | (5.3-0.52j) | (1.18-0.2j) | (300+25j) | 0.02874404-0.01003198j |
| lossless | 0.55 | 3.8 | 1.28 | 0.0 | 0.03222541-0.112433j |
| magnetic | 0.85 | (1.12-0.05j) | (3.1-0.23j) | (110-80j) | -0.03969447-0.01576881j |

| Resolution | Case | Currents | Wall s | CPU s | MiB | Within 1 dB | Worst dB | Max ΔF / peak | Cross m | Max interior |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Reduced | ordinary | 1,104 | 4.52 | 2.09 | 76.3 | 100.0% | 0.2143 | 0.03303 | 6.185e-05 | 0.0005366 |
| Reduced | inductive | 1,608 | 18.68 | 2.38 | 84.4 | 100.0% | 0.5969 | 0.2204 | 0.001968 | 0.001126 |
| Reduced | capacitive | 8,112 | 19.83 | 11.26 | 345.1 | 100.0% | 0.2638 | 0.03004 | 1.473e-05 | 0.0002407 |
| Reduced | absorber | 1,992 | 3.28 | 2.45 | 345.1 | 100.0% | 0.1939 | 0.02257 | 1.48e-05 | 0.0006464 |
| Reduced | lossless | 936 | 2.77 | 1.47 | 345.1 | 100.0% | 0.0792 | 0.01572 | 0.0001452 | 0.001015 |
| Reduced | magnetic | 1,656 | 8.05 | 2.03 | 345.1 | 100.0% | 0.3862 | 0.05428 | 0.0002011 | 0.0005962 |
| Standard | ordinary | 6,264 | 15.53 | 6.45 | 250.0 | 100.0% | 0.0594 | 0.009481 | 5.067e-06 | 0.0001351 |
| Standard | inductive | 6,264 | 8.90 | 6.84 | 261.0 | 100.0% | 0.1210 | 0.06969 | 0.0005224 | 0.0003651 |
| Standard | capacitive | 8,112 | 15.41 | 10.23 | 346.9 | 100.0% | 0.2638 | 0.03004 | 1.473e-05 | 0.0002407 |
| Standard | absorber | 6,264 | 14.85 | 6.90 | 346.9 | 100.0% | 0.0812 | 0.009424 | 1.089e-05 | 0.0001327 |
| Standard | lossless | 5,376 | 9.66 | 5.70 | 346.9 | 100.0% | 0.0339 | 0.01063 | 1.009e-05 | 0.0001963 |
| Standard | magnetic | 6,264 | 9.61 | 6.52 | 346.9 | 100.0% | 0.1249 | 0.02009 | 4.632e-05 | 0.0002175 |
| Fine | inductive | 14,208 | 71.08 | 55.51 | 721.0 | 100.0% | 0.0595 | 0.03934 | 3.136e-06 | 0.0002401 |

The 648 standard co-polar magnitudes were within 0.2638 dB. The largest normalized complex error was 0.06969. Small magnitude errors alone do not establish accurate phase. See [the coupled volume study](CELLS.md) for much coarser grids with overlapping materials and a different numerical formulation. These timings and resolutions are unsuitable for a speed comparison.

The junction unit test places two dielectrics on a conductor. Their contact ends along the line between two different impedance patches. Check the signed flux balance of every medium, the magnetic flux at the bare-metal rim, and the effect of a resistive film on the contact itself. Swapping the two bistatic directions must transpose the polarization matrix. These tests do not supply absolute truth for that junction.

## Reproduce in tools/FULL_WAVE

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
nice -n 15 python -m checks.wall_host --minimum 320 >results/wall_base.jsonl
nice -n 15 python -m checks.wall_host >results/wall_standard.jsonl
nice -n 15 python -m checks.wall_host --quality fine --kinds inductive >results/wall_fine.jsonl
python -m checks.wall_report
python -m unittest checks.test_wall_host checks.test_embedded checks.test_screens checks.test_regions checks.test_joint_symmetry checks.test_trace_law
```
