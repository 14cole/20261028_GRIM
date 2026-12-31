# Hierarchical BLAS measurements

Linux x64, AMD EPYC 9V74 80-Core Processor, four requested threads on the 100 inch assembly rocket. Each process solves 360 directions including both excitations. Some jobs shared CPU with short tests and builds. Timings are end-to-end wall times. MiB is peak process RSS. The loaded case has 100 + 15j ohms. Compare the bare PEC runs to the earlier axial discretization and the loaded ones to dense. The floor is 40 dB below the peak of the control field. These values measure changes in algebraic treatment at fixed resolution. All rows use the same compression and rank policy. Mixed uses the earlier mixture of NumPy and SciPy products. Shared uses SciPy BLAS for dense complex products inside the hierarchy.

| Model | GHz | Product | s | MiB | Assembly s | Compression s | Factor s | Solve s | Residual | Worst dB | Weaker dB |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| pec | 3 | mixed | 60.73 | 873.1 | 13.30 | 14.58 | 12.23 | 3.60 | 4.853e-06 | 0.00024853 | 0.00059075 |
| pec | 3 | shared | 50.09 | 872.5 | 12.66 | 10.97 | 5.37 | 1.55 | 4.777e-06 | 0.00025425 | 0.0007329 |
| pec | 4 | mixed | 100.20 | 1411.7 | 19.86 | 15.79 | 27.99 | 7.71 | 6.335e-06 | 0.00019423 | 0.00093397 |
| pec | 4 | shared | 71.42 | 1428.4 | 22.01 | 13.80 | 10.38 | 1.74 | 5.66e-06 | 0.00013165 | 0.0013562 |
| loaded | 3 | mixed | 158.88 | 957.9 | 34.77 | 30.65 | 38.95 | 12.03 | 1.636e-06 | 0.00032246 | 0.0021389 |
| loaded | 3 | shared | 117.66 | 959.7 | 28.09 | 23.33 | 28.28 | 7.25 | 1.609e-06 | 0.00027301 | 0.0022349 |

## Working within a file cap

A separate 1-thread check used an impedance skin at 1.5 GHz with a 42 MB scratch cap during the multipole experiment. The 13272 unknowns required 54.094 MB of assembled strips. The work file peaked at 41.989 MB and 12.105 MB stayed in RAM. At completion 0 bytes remained assigned in the file. The sweep used 24.42 s and 243.0 MiB. Compared with dense, maximum changes were 0.00016 dB above the floor, 0.00213 dB below.

## Repeat

Use [the original commands](COMPACT.md) for the mixed cases and reference fields. Repeat the two compact runs at 592cfeb replacing the tag compact with shared and use the output names shared_pec.jsonl and shared_loaded.jsonl. For the cap check and this table, run the current code.

    python -m checks.coated_suite loaded retained --ghz 1.5 --threads 1 --options '{"leaf_size":320,"scratch_dir":"scratch","scratch_gb":0.042,"angular_interpolation":false}' --reference dense > results/loaded_retained.jsonl
    python -m checks.shared_report
