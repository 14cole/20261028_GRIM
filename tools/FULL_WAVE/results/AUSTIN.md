# Austin RCS Benchmark Suite

Compare against the [University of Texas at Austin data](https://github.com/UTAustinCEMGroup/AustinCEMBenchmarks/tree/300010c59ce905326220843cfb39a1326a0dfdd1/Austin-RCS-Benchmarks) on native half-degree azimuths. The source labeled ref is the benchmark computation. meas and meas.m1 are measurements on the same nominal target. The larger meas.m2 model is excluded. Frequencies must match exactly. Compare absolute magnitudes, without clipping, gain fitting or angular shifts. No phase or cross-polarization reference is supplied here.

Each entry counts both VV and HH relative to the joint peak of the named comparison data. The weak set is more than 40 dB below that peak. See [every miss over 3 dB](austin_misses.csv). An empty weak set has zero reported weak error. A difference from measurement can include errors in geometry, material data or the experiment. Agreement with a second calculation alone cannot establish accuracy.

## FULL_WAVE against each data source

| Run | Target | GHz | Versus | Through floor | Within 1 dB | >3 dB | Worst dB | Az, channel | Weak | Weak >3 | Weak worst dB |
|:---|:---|---:|:---|---:|---:|---:|---:|:---|---:|---:|---:|
| low | IIA | 2.56 | ref | 350 | 100.00% | 0 | 0.320 | 40.5° HH | 12 | 0 | 0.029 |
| low | IIB | 2.56 | ref | 354 | 100.00% | 0 | 0.287 | 39° HH | 8 | 0 | 0.015 |
| low | IIB | 2.56 | meas.m1 | 354 | 100.00% | 0 | 0.962 | 13° HH | 8 | 0 | 0.216 |
| low | IIC | 2.56 | ref | 344 | 100.00% | 0 | 0.448 | 63.5° HH | 18 | 0 | 1.830 |
| low | IIC | 2.56 | meas.m1 | 362 | 20.99% | 188 | 46.517 | 61.5° HH | 0 | 0 | 0.000 |
| low | IIIA | 3.5 | ref | 722 | 99.58% | 1 | 3.861 | 130° HH | 0 | 0 | 0.000 |
| low | IIIA | 3.5 | meas.m1 | 722 | 59.83% | 14 | 6.780 | 130° HH | 0 | 0 | 0.000 |
| low | IIIB | 2.58 | ref | 722 | 99.72% | 0 | 1.808 | 160.5° HH | 0 | 0 | 0.000 |
| low | IIIB | 2.58 | meas | 718 | 97.77% | 1 | 3.257 | 161° HH | 4 | 2 | 6.952 |
| low | IIIC | 2.58 | ref | 722 | 99.03% | 0 | 1.105 | 179.5° HH | 0 | 0 | 0.000 |
| low | IIIC | 2.58 | meas | 722 | 99.31% | 0 | 1.181 | 63° VV | 0 | 0 | 0.000 |
| low | IIID | 2.58 | ref | 722 | 100.00% | 0 | 0.829 | 176.5° HH | 0 | 0 | 0.000 |
| low | IIID | 2.58 | meas | 722 | 98.34% | 0 | 1.539 | 61.5° VV | 0 | 0 | 0.000 |
| verify | IIIA | 3.5 | ref | 722 | 99.72% | 0 | 1.055 | 129.5° HH | 0 | 0 | 0.000 |
| verify | IIIA | 3.5 | meas.m1 | 722 | 59.00% | 16 | 4.307 | 43.5° VV | 0 | 0 | 0.000 |
| verify | IIIB | 2.58 | ref | 722 | 100.00% | 0 | 0.285 | 161° HH | 0 | 0 | 0.000 |
| verify | IIIB | 2.58 | meas | 718 | 98.19% | 0 | 2.300 | 161° HH | 4 | 2 | 5.367 |
| verify | IIC | 2.56 | ref | 344 | 100.00% | 0 | 0.436 | 12.5° VV | 18 | 0 | 1.594 |
| verify | IIC | 2.56 | meas.m1 | 362 | 20.44% | 190 | 47.729 | 61.5° HH | 0 | 0 | 0.000 |
| verify | IIB | 2.56 | ref | 354 | 100.00% | 0 | 0.138 | 39.5° HH | 8 | 0 | 0.004 |
| verify | IIB | 2.56 | meas.m1 | 354 | 100.00% | 0 | 0.914 | 13° HH | 8 | 0 | 0.212 |

## Benchmark computation against measurement

This comparison uses the same rule, with measurement as the denominator. It runs independently of FULL_WAVE. Problems without both kinds of data at the same frequency have no row.

| Run | Target | GHz | Versus | Through floor | Within 1 dB | >3 dB | Worst dB | Az, channel | Weak | Weak >3 | Weak worst dB |
|:---|:---|---:|:---|---:|---:|---:|---:|:---|---:|---:|---:|
| UT ref | IIB | 2.56 | meas.m1 | 354 | 100.00% | 0 | 0.873 | 13° HH | 8 | 0 | 0.216 |
| UT ref | IIC | 2.56 | meas.m1 | 362 | 15.47% | 189 | 48.154 | 61.5° HH | 0 | 0 | 0.000 |
| UT ref | IIIA | 3.5 | meas.m1 | 722 | 58.03% | 15 | 4.238 | 43.5° VV | 0 | 0 | 0.000 |
| UT ref | IIIB | 2.58 | meas | 718 | 98.19% | 0 | 2.015 | 161° HH | 4 | 2 | 5.144 |
| UT ref | IIIC | 2.58 | meas | 722 | 99.03% | 0 | 1.317 | 63° VV | 0 | 0 | 0.000 |
| UT ref | IIID | 2.58 | meas | 722 | 100.00% | 0 | 0.984 | 161° VV | 0 | 0 | 0.000 |

## Resources and warnings

Linux x64 on AMD EPYC 9V74 80-Core Processor, 4 threads. Each command starts a new process. Wall time includes geometry construction and the full sweep. Peak memory is process high water. Adjacent short tests can contend for CPU. The table above gives the errors for each run.

| Run | Target | GHz | Currents | s | MiB | Warning or refusal |
|:---|:---|---:|---:|---:|---:|:---|
| low | IIA | 2.56 | 2832 | 1.53 | 140.9 | – |
| low | IIB | 2.56 | 4152 | 1.79 | 171.0 | Exterior fields fail to cancel inside the body (maximum 0.426 times the incident field). Check mesh resolution, resonances and material interfaces |
| low | IIC | 2.56 | 8256 | 5.13 | 344.4 | – |
| low | IIIA | 3.5 | 3474 | 4.60 | 248.7 | – |
| low | IIIB | 2.58 | 6948 | 10.87 | 440.6 | – |
| low | IIIC | 2.58 | 5698 | 13.76 | 352.1 | – |
| low | IIID | 2.58 | 7156 | 13.38 | 453.6 | Conducting sheet at a material interface. Check rim currents and resonances under refinement |
| verify | IIIA | 3.5 | 5184 | 68.62 | 370.1 | 2 samples differ by over 1 dB under refinement |
| verify | IIIB | 2.58 | 10368 | 143.49 | 737.1 | 1 samples differ by over 1 dB under refinement |
| verify | IIC | 2.56 | 11712 | 115.57 | 538.3 | – |
| verify | IIB | 2.56 | 5856 | 31.47 | 235.6 | Exterior fields fail to cancel inside the body (maximum 0.429 times the incident field). Check mesh resolution, resonances and material interfaces |

## Reproduce

From tools/FULL_WAVE with thread counts set as in README.md. Network access is only needed for the initial download. Run these commands in Bash. Each group overwrites its own result file.

```bash
python -m checks.austin_download --descriptions
python -m checks.austin IIA --band 0 --options '{}' > results/austin_low.jsonl
python -m checks.austin IIB --band 0 --options '{}' >> results/austin_low.jsonl
python -m checks.austin IIC --band 0 --options '{}' >> results/austin_low.jsonl
python -m checks.austin IIIA --band 0 --options '{}' >> results/austin_low.jsonl
python -m checks.austin IIIB --band 0 --options '{}' >> results/austin_low.jsonl
python -m checks.austin IIIC --band 0 --options '{}' >> results/austin_low.jsonl
python -m checks.austin IIID --band 0 --options '{}' >> results/austin_low.jsonl
python -m checks.austin IIIA --band 0 --options '{"verify":true}' > results/austin_verify.jsonl
python -m checks.austin IIIB --band 0 --options '{"verify":true}' >> results/austin_verify.jsonl
python -m checks.austin IIC --band 0 --options '{"verify":true}' >> results/austin_verify.jsonl
python -m checks.austin IIB --band 0 --options '{"verify":true}' >> results/austin_verify.jsonl
python -m checks.austin_report results/austin_low.jsonl results/austin_verify.jsonl
```
