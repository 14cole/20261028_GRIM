# Loaded skin and explicit layer on the finned body

Linux x64, AMD EPYC 9V74 80-Core Processor, 4 threads, one fresh process per measurement. The 100 inch GRIM assembly rocket, 360 azimuths at zero elevation. Some timings overlap other experiments or short test runs. MiB is peak process RSS. Each solve includes mesh generation. The [raw fields](coating.csv) are in meters, with the phase of the mesh origin for positive time convention.

## 100 + 15j ohm opaque impedance, 1.5 GHz

Compare both copolar fields with the finest impedance run. The two cross channels vanish in the symmetry plane. Exact fields are unknown. The reference uses spacing 0.132 wavelength, grading 0.55, fine quadrature and compression tolerance 5e−6. The survey rows differ in factorization on the same mesh. The [miss list](coating_misses.csv) includes every difference exceeding 3 dB on either side of the floor 40 dB below the joint reference peak.

| Solve | Currents | s | MiB | Above floor | Within 1 dB | >3 dB | Worst dB | Weak >3 | Weak worst dB | Max ΔF / peak |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| survey dense | 13272 | 12.90 | 572.1 | 648 | 91.98% | 2 | 4.4278 | 12 | 15.0567 | 0.0080 |
| survey symmetric | 13272 | 35.03 | 250.1 | 648 | 91.98% | 2 | 4.4278 | 12 | 15.0570 | 0.0080 |
| standard symmetric | 20496 | 29.09 | 440.9 | 648 | 97.84% | 0 | 1.5651 | 4 | 7.4000 | 0.0037 |
| fine symmetric | 38856 | 137.98 | 868.9 | control | – | – | – | – | – | – |

## Physical 2 mm layer over metal

The layer has εr = 2.72 − 0.08j and μr = 1.15 − 0.02j. It is a different boundary value problem from the impedance example. The sharp miter at the fin needs an explicit limit of 12 layer depths. Inspect the fabricated shape before using this idealization. The default limit rejects this offset.

The 1.5 GHz survey run used 56772 currents and took 259.08 s with 1246.3 MiB peak. Projected residual 1.078e-05, interior peak 0.006773, reciprocity error 2.018e-16 of peak and held angle error 2.391e-07 of peak. These checks do not estimate the discretization or modeling error. The physical error is unknown.

Paired coating meshes. Miter length up to 10.25 times depth. Local normal advance 0.7693 to 1.148 times depth.

### Initial large layer plans

The following rows only timed preflight. No field was requested. The forecast is the internal cost model, with decimal GB. No accuracy can be inferred.

| GHz | Plan s | MiB | Currents | Forecast s | Working GB | Disk GB | Decision |
|---:|---:|---:|---:|---:|---:|---:|:---|
| 3 | 14.48 | 214.4 | 218160 | 14289 | 6.58 | 13.55 | Planned |
| 4 | 5.56 | 149.7 | – | – | – | – | Remeshed coating folds at an edge. Refine or draw explicit interfaces |
| 10 | 1.57 | 91.5 | – | – | – | – | About 1,415,198 currents would exceed the surface mesh limit. Check units and frequency |

## Repeat

The dense and symmetric impedance controls were recorded at 5920606 and 4864bee, respectively. Use 6dd2787 for the production numerics of the other original rows. Run from tools/FULL_WAVE. On this checkout omit --collect to regenerate the report from the saved archive. Shell redirections below assume UTF-8.

```sh
python -m checks.coated_suite loaded dense --ghz 1.5 3 --options '{"algorithm":"dense"}' > results/loaded_dense.jsonl
python -m checks.coated_suite loaded symmetric --ghz 1.5 3 --reference dense --options '{"scratch_dir":"scratch","cache_waves":true}' > results/loaded_symmetric.jsonl
python -m checks.coated_suite loaded fine --ghz 1.5 --reference dense > results/loaded_fine.jsonl
python -m checks.coated_suite loaded standard --ghz 1.5 --reference fine --options '{"quality":"standard"}' > results/loaded_standard.jsonl
python -m checks.coated_suite layer survey --ghz 1.5 --options '{"miter_limit":12,"scratch_dir":"scratch","cache_waves":true}' > results/layer_survey.jsonl
python -m checks.coated_suite layer large --ghz 3 4 10 --plan --options '{"miter_limit":12,"scratch_dir":"scratch","scratch_gb":29.3,"leaf_size":2048}' > results/layer_large_plans.jsonl
python -m checks.coating_report --collect
```
