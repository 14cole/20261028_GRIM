# Bundled BLAS thread control

GHOST imports `threadpool_limits` and `threadpool_info` from this package.
No separate threadpoolctl installation is required. An installed copy is not
used by GHOST, so local and HPC workers use the same implementation.

| Python | Implementation | License |
| --- | --- | --- |
| 3.10 and newer | `_threadpoolctl.py`, threadpoolctl 3.6.0 | `LICENSE-3.6.0.txt` |

The implementation is derived from threadpoolctl 3.6.0 with its Windows and
Linux library-discovery paths. The upstream BSD 3-Clause license is included.
The source filename keeps imports private to GHOST.

Upstream: https://github.com/joblib/threadpoolctl

| File | SHA-256 |
| --- | --- |
| `_threadpoolctl.py` | `a6da2760677499f1349ff38edd99f75a40d72e9952271b4f2b4c7e1ef3f13367` |
| `LICENSE-3.6.0.txt` | `81ac619075248b06e53660b652d10e485f4675f5d0ae0f97ea22370da1f7e23b` |

Copy this entire directory with the backend. NumPy and SciPy remain external
dependencies. Thread limits apply to their supported native BLAS libraries;
they do not replace those libraries or the solver's assembly-thread controls.
