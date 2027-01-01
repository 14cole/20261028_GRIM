# Resuming verification after a stop

Run the [sheet example](../examples/band.json) on 360 azimuths, 3 elevations, 33 frequencies across the same interval and 4 channels. Choose survey resolution, a shared band mesh and `verify=true`. Solve each requested frequency and angle directly. Use a fresh process per step. The control is a complete run without checkpoints. The question is whether the two grids and their differences survive cancellation and resumption. There is no independent physical reference.

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota, four native and BLAS workers. Report elapsed time inside the CLI, including the final write and all checkpoint I/O. MiB is peak process RSS including GRIM loading and comparison. Cache bytes count the complete files in the resume directory. No matrix factors are stored there.

| Step | Exit | s | MiB | Saved | Reused | Cache bytes | New meshes | ΔF / peak | Δ refinement, m | Δ signed change, dB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| direct | 0 | 55.765 | 120.6 | 0 | 0 | 0 | 2 | 0 | 0 | 0 |
| stop | 130 | 12.300 | 120.6 | 5 | 0 | 955,821 | – | – | – | – |
| restart | 0 | 49.753 | 120.9 | 28 | 5 | 6,308,125 | 2 | 0 | 0 | 0 |
| sparse | 0 | 9.576 | 120.6 | 6 | 27 | 6,307,997 | 2 | 0 | 0 | 0 |
| complete | 0 | 0.142 | 98.5 | 0 | 33 | 6,307,997 | 0 | 0 | 0 | 0 |
| damaged | 2 | 0.064 | 74.6 | 0 | 3 | 6,308,005 | – | – | – | – |

All 142,560 complex samples in each completed output were loaded through `RcsGrid.load`. Check the axes, polarization order, raw field, power, phase and amplitude conventions. Compare the complete complex field with the direct run, relative to the control peak at each frequency. Also report the maximum absolute differences in the two saved refinement arrays. In addition require exact agreement of all three arrays on the full cache hit with the previous partially regenerated result.

The direct comparison of the two mesh resolutions themselves gives 0.4312 dB worst through the 40 dB floor and 0.06047 dB among weaker looks above 10⁻¹² times the frequency peak. The largest apparent leakage below that is 4.404e-17 m. The largest returned relative residual is 8.824e-15.

After 5 completed checkpoints, request cancellation by creating the stop file at the fine-grid preflight of the next frequency. The CLI returned after 0.00110 s. This one observation does not bound cancellation inside a factorization. Check that the old output is unchanged and there are no partial files. Restart, then move the files at indices 0, 4, 5, 7, 10 and the final index aside and repeat. After loading the fully populated set, put the complete file for index 2 in place of index 3. Require a refusal and preservation of the previous output. The test uses a private temporary directory.

## Repeat from tools/FULL_WAVE

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -m checks.restart >results/restart.jsonl
python -m checks.restart_report
python -m unittest checks.long.Long.test_cli_restart
~~~

The last command uses a smaller job as a regression test on both OS targets. See the [individual records](restart.jsonl) for versions and per-step checks.
