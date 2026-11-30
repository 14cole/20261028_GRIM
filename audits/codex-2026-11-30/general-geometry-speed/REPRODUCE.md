# Reproducing the general-geometry speed checks

Use GHOST at main commit `394f7826bd80e69c71cd0d749424bcf45331c0be` and its pinned Linux environment. Set `GRIM_ROOT` to that checkout. The study used Python 3.12, the release NumPy/SciPy 2.4.6/1.17.1 and a C compiler for the standalone research kernels. The archived `.grim` and `.npz` files carry the complex fields. Use a fresh extraction for new timing measurements and keep the original archive for comparison.

From the directory containing EVIDENCE.zip and ARCHIVE.json, compare the archive digest with ARCHIVE.json and verify every payload.

```sh
sha256sum EVIDENCE.zip
unzip -qo EVIDENCE.zip
sha256sum -c SHA256SUMS > checksum-verification.log
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHON="$(command -v python)"
```

Set BENCH_CPU to an available CPU and run one paired timing series at a time. The measured times in the archive were obtained on a shared machine. Use the individual guides for original order, instruments, and the distinction between fixed-mesh and Automatic.

- Dense compiled kernel and five geometries. [Build, validation and timings](dense/REVIEW.md)
- Compressed assembly and padding experiment. [Profile and paired checks](compressed/REVIEW.md)
- Higher-order illumination and observation integrals. [Independent integration and complete job commands](moments/REVIEW.md)
- Cross-cluster basis inspection. [Sources, tolerances and verification](shared/REVIEW.md)

- Actual product eligibility in complete native jobs. [Call trace and timing](apply_counts/REVIEW.md)
- Predicting unseen matrix interactions from selected source columns. [Reproducible failure and held-out checks](transfer/REVIEW.md)

Earlier studies with separate evidence archives are linked directly from the historical report. [Earlier general-purpose investigations](prior/REVIEW.md)
