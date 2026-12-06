# Certified Dense field comparison on the shipped two-dielectric body

GHOST published a certified field in both runs. The standard SciPy 1.17.1 wheel (OpenBLAS 0.3.30) and the candidate LP64 OpenBLAS 0.3.34.0.0 provider returned identical bytes at all 180 monostatic angles in TE and TM. Both coarse fields also matched exactly. Comparison used the actual complex arrays in results/, including phase.

The fixture is tools/GHOST/ghost_backend/geometry/geometries/material_examples/type5_two_dielectrics.geo at b541b71. Its 0.10 m square shell has relative permittivity 2.2−0.01i and surrounds a 0.05 m concentric square core with relative permittivity 4.4−0.10i. The geometry file SHA-256 is 5d275e41c5efdb274fe5d9c5313a33266ade07b0e1672333a07c56e69980f8bf.

At 0.8 GHz the public run_fresh certified solver used 88 and 124 linear panels, corresponding to 176 and 248 unknowns. It published the fine mesh. The maximum normalized complex change under refinement was 0.000807 for TE and 0.000628 for TM. The worst residual was 4.13e-14 and the condition estimate was 798.12 in both runs.

| SciPy's actual LAPACK provider | Complete wall time | Peak process-tree RSS |
| --- | ---: | ---: |
| Stock LP64 OpenBLAS 0.3.30 | 4.43 s | 141.1 MiB |
| Candidate LP64 OpenBLAS 0.3.34.0.0 | 3.90 s | 132.8 MiB |

Both ran on two pinned CPUs on the Intel Xeon Platinum 8573C under Haswell dispatch. The solver chose one BLAS thread for each small LU, consistent with its rule for matrices with at most 256 rows. This single pair supports agreement on this small dielectric solve. It cannot establish performance or the safety of large two-thread factorizations.

To reproduce, use Python 3.13 with numpy==2.4.6 scipy==1.17.1 psutil==7.2.2 threadpoolctl==3.6.0 and mpmath==1.4.1, in two isolated copies. In the candidate only, use the parent directory's prepare_test_overlay.py with the Linux scipy-openblas32==0.3.34.0.0 wheel and set PYTHONPATH to the generated directory. In the stock copy use the standard unmodified SciPy 1.17.1 wheel. control.py verifies the actual shared-library hash and thread settings.

From the repository root, run the following command once per environment, setting MODE to stock or candidate.

```bash
D=audits/codex-2026-12-06/openblas034-native-linux/small-control
G=tools/GHOST/ghost_backend/geometry/geometries/material_examples/type5_two_dielectrics.geo
export OPENBLAS_CORETYPE=Haswell OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
taskset -c 2,3 python "$D/measure.py" "$D/results/$MODE" python "$D/control.py" "$MODE" . "$G" 0.8 "$D/results/$MODE" --budget 2 --mode dense --dump-every 0
python "$D/score.py"
```

The initial observer enforced two threads at every LU and stopped before either library factored a matrix. setup-check/ retains these two diagnostic JSON records. The scored runs record the actual small-matrix thread counts and compare them between libraries.
