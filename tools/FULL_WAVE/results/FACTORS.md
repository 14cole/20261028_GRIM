# Bounds on live factor storage

Linux x64 on AMD EPYC 9V74 80-Core Processor, 1 thread. Each solve is a separate process. These tests shared the CPU with the longer 10 GHz sweep. Use the times to interpret the cost of data movement with caution. The process high-water mark includes Python and the synthetic test. Only the factorization phase has a reduced allowance. The assembly and substitution budgets in the application include additional workspace estimates.

The matrix is diagonal plus a fixed-seed complex perturbation of rank 48. Its size is 4096. The right-hand sides are constructed from 48 independent, known solutions. General and reciprocal matrices use distinct products. Test every column against those solutions and apply the original matrix to each answer. Residual and solution error are the maximum relative Euclidean errors across columns. No radar fields enter this algebra test. Failed rows give elapsed time up to the refusal. File peak is separate from total transfers.

| Version | Symmetric | Cap MiB | s | Process MiB | Factor work MiB | File MiB | Reused MiB | Read MiB | Residual | Solution error |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| before | no | 100 | 3.204 | 147.2 | 28.45 | 31.02 | 0.00 | 31.02 | 5.494e-07 | 5.548e-07 |
| before | no | 16 | 1.918 | 147.2 | – | 31.02 | 0.00 | 20.40 | refused | – |
| before | no | 8 | 2.314 | 147.2 | – | 31.02 | 0.00 | 12.52 | refused | – |
| before | yes | 100 | 2.901 | 146.1 | 22.49 | 23.58 | 0.00 | 23.58 | 2.681e-07 | 2.697e-07 |
| before | yes | 16 | 2.171 | 146.1 | – | 23.58 | 0.00 | 17.20 | refused | – |
| before | yes | 8 | 2.618 | 146.2 | – | 23.58 | 0.00 | 9.70 | refused | – |
| after | no | 100 | 1.372 | 147.2 | 28.45 | 31.02 | 0.00 | 31.02 | 5.494e-07 | 5.548e-07 |
| after | no | 16 | 1.627 | 147.0 | 15.93 | 31.02 | 15.02 | 63.05 | 5.494e-07 | 5.548e-07 |
| after | no | 8 | 1.763 | 147.2 | – | 31.02 | 2.00 | 12.52 | refused | – |
| after | yes | 100 | 2.779 | 145.8 | 22.49 | 23.58 | 0.00 | 23.58 | 2.681e-07 | 2.697e-07 |
| after | yes | 16 | 2.094 | 146.1 | 15.92 | 23.58 | 8.56 | 41.83 | 2.681e-07 | 2.697e-07 |
| after | yes | 8 | 2.722 | 146.2 | 7.98 | 23.58 | 17.88 | 82.58 | 2.792e-07 | 2.806e-07 |
| deferred | no | 100 | 3.099 | 147.4 | 25.48 | 31.02 | 0.00 | 31.02 | 5.494e-07 | 5.548e-07 |
| deferred | no | 16 | 2.080 | 147.2 | 15.99 | 31.02 | 18.27 | 62.30 | 5.494e-07 | 5.548e-07 |
| deferred | no | 8 | 1.687 | 147.4 | 7.99 | 31.02 | 28.03 | 92.32 | 5.501e-07 | 5.553e-07 |
| deferred | yes | 100 | 2.940 | 146.4 | 22.52 | 23.58 | 0.00 | 23.58 | 2.681e-07 | 2.697e-07 |
| deferred | yes | 16 | 2.376 | 146.4 | 15.96 | 23.58 | 11.22 | 44.48 | 2.681e-07 | 2.697e-07 |
| deferred | yes | 8 | 1.901 | 146.4 | 7.98 | 23.58 | 22.03 | 80.73 | 2.681e-07 | 2.697e-07 |

## Reproduce in tools/FULL_WAVE

Use the same checks/factor_budget.py for every version. For before, copy the harness into a separate checkout with the implementation at f1e3122. For after, use bed7653, where completed subfactors can move to disk. Deferred also lets parent matrices move while their children are factored. Use the indicated implementation for each run, then regenerate the table with all JSON lines files present.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for s in '' --symmetric; do for n in 100 16 8; do
    python -m checks.factor_budget $s --mib "$n"
done; done > results/factor_VERSION.jsonl
python -m checks.factor_report results/factor_before.jsonl results/factor_after.jsonl results/factor_deferred.jsonl
```
