# Reproducing the funded control

The public fixed-mesh solve uses the unchanged files under `tools/GHOST` from product commit `b541b71`. The geometry, angle sequence, polarization and panel count match Claude's completed P1 stages at `3ca9d3d`. The executable workflow on this branch selects a fresh Linux x86-64 machine. The test records the kernel the runner chooses by default. The separate certified Linux runs exercise two-thread Haswell dispatch.

On a disposable Linux x86-64 test machine with CPython 3.13, at least 13 GiB of solver RAM and free scratch, from the root of this research checkout:

```bash
A=audits/codex-2026-12-06/openblas-qualification
S=$(mktemp -d)
python3.13 -m venv "$S/venv"
P="$S/venv/bin/python"
"$P" -m pip install --only-binary=:all: numpy==2.4.6 scipy==1.17.1 scipy-openblas32==0.3.34.0.0 psutil==7.2.2 threadpoolctl mpmath==1.4.1
site_dir=$("$P" -c 'import sysconfig; print(sysconfig.get_path("purelib"))')
"$P" "$A/prepare_test_overlay.py" --scipy-root "$site_dir" --blas-root "$site_dir" --out "$S/qualified"
mkdir -p "$S/output"
export PYTHONPATH="$S/qualified:$PWD/tools/GHOST"
export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2
export GHOST_QUALIFICATION_TRACE="$S/output/binding.jsonl"
"$P" "$A/measure.py" "$S/output/job" "$P" "$A/qualified_run.py" "$A/funded.py" --budget 13 --out "$S/output"
```

`comparison.json` contains the field comparison and numerical diagnostics. `binding.jsonl` identifies the shared library providing SciPy's complex LU entry point and records the thread count for each factorization. `job.external.json` contains the process return code and peak process-tree RSS. `fields.npz` contains all 180 complex values for each polarization. The original files and hashes are listed in `reference/sources.json`.

For a certified run archived with Claude's event schema, independently rescore all completed stages with their mesh digests:

```bash
"$P" "$A/compare_stages.py" path/to/dense.events.jsonl --out "$S/stage-comparison.json"
```

The candidate in this test is a private copy of SciPy in the disposable directory. Installing scipy-openblas32 alongside the project's normal SciPy wheel leaves that wheel's bundled LU provider in effect. The test copy checks the actual binding before calling the application.
