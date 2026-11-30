# Reproduce the 20-polygon tests

The original study comparator was 8cb6a60 on claude/stoic-johnson-3i6k4f. Use its original four audit directories with their layout intact, and GHOST main 394f782 with its native libraries. Use a clean, writable copy of this directory. Fresh measurements on Linux with Python 3.12.14, release NumPy/SciPy 2.4.6/1.17.1 and psutil. Each measurement starts one fresh worker. Set BENCH_CPU to a CPU allowed by your container. The literal inputs are already supplied.

```sh
export GRIM_ROOT=/absolute/path/to/394f782
export CLAUDE_REVIEW=/absolute/path/to/8cb6a60/audits/claude-2026-11-30/frontier-review
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export BENCH_CPU=0
python array_geometry.py
PYTHON=python sh cost_series.sh
for c in repeat20 distinct20; do
    for m in ref1 ref2 ref_p2 ref3; do python run.py "$c" "$m" ref --cpu "$BENCH_CPU"; done
    python run.py "$c" shipping20 r1 --cpu "$BENCH_CPU"
    python run.py "$c" maps6 supplemental --cpu "$BENCH_CPU"
    python run.py "$c" standard20 supplemental --cpu "$BENCH_CPU"
done
PYTHON=python sh supplementary_series.sh
python run.py repeat20 maps_no_reuse supplemental --cpu "$BENCH_CPU"
python run.py repeat20 maps_ref supplemental --cpu "$BENCH_CPU"
python six_metrics.py
python score.py
python verify.py
```

To regenerate the reference solves in a copy containing archived data, first move the existing `results/*-ref.npz` and corresponding `*-ref.host.json` out of the way, or use an empty results directory. The launcher skips completed reference jobs. The experiment levels, costs and target checks are fixed in PLAN.md. REFERENCE_NOTE.md explains the additional reference rung; it never changed a candidate's or shipping's original generation/acceptance rule. The stricter six-limit sensitivity and lower-input-density sensitivity are supplemental tests, distinct from the predeclared comparisons.

The shell and Python drivers work against absolute source directory environment variables; the fallback setup expects sibling `../claude` and `../main`. No persistent map or field cache is used. There are 180 angular RHSs, 2 polarizations and one frequency, 5 GHz. Process-tree RSS is sampled at 5 ms and duplicated shared pages would count for separate descendant processes. Wall clock starts at process launch and ends when the worker exits; the outer monitoring process is excluded. CPU time includes all in-process numerical work and differs with CPU contention and frequency throttling. The candidate computes a matrix condition estimate at every polarization and level. Published NPZ files retain every comparison level. The native shipping run charges both its internal hp search and any outer 32/48/64 PPW retry. The shipping output stores the final complex fields and its original rejection text and policy; native library mapping is checked. NPZ is used equally for both numerical jobs. Release GUI interaction, GRIM-format export, physical Windows and 32 GB hardware are outside these runs.
