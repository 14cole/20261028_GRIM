"""The start of the process in which a body is solved in full wave."""


def begin(connection, threads):
    # Before NumPy and SciPy load the library that does the sums, which reads this once.
    import os
    for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[name] = str(threads)
    from ghost_backend.bor.near_parallel import _watch_parent
    _watch_parent()
    from GRIM_Backend.po.calculation import full_wave
    full_wave.serve(connection)
