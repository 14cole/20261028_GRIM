"""Opt-in reference-only storage for an admitted dense regional matrix on Windows.

The original allocator site, admission calls, precision, workload and full price
of the matrix in RAM are preserved. No product source is written to disk.
"""

import gc
import hashlib
import importlib.util
import msvcrt
import tempfile
from contextlib import ExitStack, contextmanager
from functools import cache
from pathlib import Path
from types import FunctionType

import numpy as np
from common import OUT


@cache
def library():
    spec = importlib.util.spec_from_file_location(
        "owned_storage", OUT / "storage" / "owned_storage.pyd"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SCATTER_HASH = "aa5ac268632a746a85012eb9b35de2d8919142d0977e44b092e0451b2c625f27"


class FileStorage:
    def __init__(self, out, stack, records):
        self.out, self.stack, self.records = out, stack, records

    def __getattr__(self, k):
        return getattr(np, k)

    def zeros(self, shape, dtype, order):
        from ghost_backend.execution import dense_memory
        from ghost_backend.execution.cpu import current_state
        from ghost_backend.linalg.residual_spool import require_spool_space

        n, m = map(int, shape)
        assert n == m and order == "F" and np.dtype(dtype) == np.dtype(np.complex128)
        size = n * m * 16
        plan = dense_memory.current(n)
        assert plan and plan["model"] == "dense_phase_v1" and not plan["paired_assembly"]
        assert plan["matrix_bytes"] == size and plan["peak_bytes"] >= size
        assert plan["phase_bytes"]["assembly"] >= size
        assert plan["residual_storage"] == plan["residual_storage_requested"] == "disk"
        assert dense_memory.disk_backed_scratch(self.out)
        # The original spool has its own independent check. Also reserve room
        # here for both large files if the volumes coincide.
        require_spool_space(2 * size, self.out)
        file = self.stack.enter_context(tempfile.TemporaryFile(dir=self.out, prefix="matrix-"))
        file.truncate(size)
        get = np._core.multiarray.get_handler_name
        previous = get()
        matrix = library().empty(msvcrt.get_osfhandle(file.fileno()), n)
        assert get() == previous and get(matrix) == "ghost_reference_file"
        assert (
            matrix.base is None
            and matrix.flags.owndata
            and matrix.flags.f_contiguous
            and matrix.flags.writeable
        )
        width = max(1, (16 << 20) // (16 * n))
        state = current_state()
        assert state is not None
        for k in range(0, n, width):
            state.checkpoint()
            matrix[:, k : k + width].fill(0)
        self.records.append(
            dict(
                n=n,
                buffer_bytes=size,
                original_spool_bytes=plan["temporary_disk_bytes"],
                admission_bytes=plan["peak_bytes"],
                assembly_forecast_bytes=plan["phase_bytes"]["assembly"],
                residual_storage=plan["residual_storage"],
                matrix_charged_in_full=True,
                handler=get(matrix),
            )
        )
        return matrix


@contextmanager
def mapping(out, records):
    from ghost_backend.twod.assembly import scatter

    assert library().live() == 0
    original = scatter._prepare_system
    assert (
        hashlib.sha256(Path(scatter.__file__).read_text(encoding="utf8").encode()).hexdigest()
        == SCATTER_HASH
    )
    # Only this function sees the allocation proxy. All operations other than
    # its single np.zeros allocation resolve to the original NumPy functions.
    with ExitStack() as stack:
        local = dict(original.__globals__, np=FileStorage(out, stack, records))
        mapped = FunctionType(
            original.__code__, local, original.__name__, original.__defaults__, original.__closure__
        )
        mapped.__kwdefaults__ = original.__kwdefaults__
        scatter._prepare_system = mapped
        before = len(records)
        try:
            yield
            assert len(records) == before + 1
            gc.collect()
            assert library().live() == 0
            records[-1]["released"] = True
        finally:
            scatter._prepare_system = original
