"""CPU LAPACK microbenchmark, single thread. One representative frequency repeated by projection."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
import scipy.linalg as la
from time import perf_counter
import csv


def timing(n=3324, k=360 * 4 * 2):
    rng = np.random.default_rng(81)

    def rand(a, b):
        z = rng.standard_normal((b, a, 2), dtype=np.float32)
        return z.view(np.complex64)[:, :, 0].T

    A = rand(n, n)
    A[np.diag_indices(n)] += 3 * np.sqrt(n)
    B = rand(n, k)
    start = perf_counter()
    lu = la.lu_factor(A, overwrite_a=True, check_finite=False)
    fact = perf_counter() - start
    print("factor seconds", fact)
    base = None
    with open("data/timing.csv", "w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "n batch factor_s solve_s projected_20_min storage_MiB relative_solution_change".split()
        )
        for batch in [k, 128, 32, 1]:
            result = np.empty_like(B)
            start = perf_counter()
            for j in range(0, k, batch):
                result[:, j : j + batch] = la.lu_solve(
                    lu, B[:, j : j + batch], check_finite=False
                )
            dt = perf_counter() - start
            if base is None:
                base = result
            err = np.linalg.norm(result - base) / np.linalg.norm(base)
            row = [
                n,
                batch,
                fact,
                dt,
                20 * (dt + fact) / 60,
                8 * n * (n + batch) / 2**20,
                err,
            ]
            print(*row, flush=True)
            w.writerow(row)


if __name__ == "__main__":
    timing()
