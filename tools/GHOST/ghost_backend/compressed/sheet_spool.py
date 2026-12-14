"""Private scratch storage for the second mixed-sheet polarization."""
import hashlib
import tempfile
import warnings
import weakref
from contextlib import contextmanager
from threading import Lock

import numpy as np

from ghost_backend.execution.metrics import timed_stage
from ghost_backend.execution.options import temporary_directory

# Assembly can read one such block per worker for weighting, norm and
# validation passes. Larger blocks stay resident until validation is over.
BLOCK_READ_LIMIT = 16 * 1024**2


class SheetScratchError(OSError):
    """Only scratch I/O errors permit independent reassembly."""


@contextmanager
def _scratch_io():
    try:
        yield
    except InterruptedError:
        raise
    except OSError as exc:
        raise SheetScratchError(str(exc)) from exc


class _StoredBlock:
    """A read-only block during assembly. Reload ordinary arrays before use."""

    def __init__(self, file, lock, value):
        self.file, self.lock = file, lock
        self.shape, self.dtype, self.nbytes = value.shape, value.dtype, value.nbytes
        data = memoryview(np.ascontiguousarray(value)).cast('B')
        self.offset = file.seek(0, 2)
        self.digest = hashlib.sha256(data).digest()
        if file.write(data) != self.nbytes:
            raise OSError('Incomplete TM block write.')

    def read(self):
        value = np.empty(self.shape, dtype=self.dtype)
        data = memoryview(value).cast('B')
        with _scratch_io(), self.lock:
            self.file.seek(self.offset)
            if self.file.readinto(data) != self.nbytes:
                raise OSError('Truncated TM block.')
        if hashlib.sha256(data).digest() != self.digest:
            raise SheetScratchError('TM block checksum mismatch.')
        return value

    def __getitem__(self, indices):
        return self.read()[indices]


class SheetSpool:
    """One file per TE/TM pair. The assembly session owns it until TM starts."""

    @classmethod
    def try_open(cls):
        """Fall back to separate assembly before issuing any paired queries."""
        from ghost_backend.execution.dense_memory import scratch_available
        from ghost_backend.execution.memory_budget import current
        ledger = current()
        plan = (ledger.plan or {}) if ledger is not None else {}
        if plan.get('paired_assembly') is False:
            return None
        ready, reason = scratch_available(plan.get('operator_bytes', 0))
        if ready:
            try:
                return cls()
            except OSError as exc:
                reason = str(exc)
        warnings.warn(f'Separate sheet assembly because TM scratch is unavailable ({reason}).',
                      RuntimeWarning, stacklevel=2)
        return None

    def __init__(self):
        self.file = tempfile.TemporaryFile(prefix='ghost-sheet-', dir=temporary_directory())
        # A canceled sweep may discard the session without taking TM.
        self._cleanup = weakref.finalize(self, self.file.close)
        self.lock = Lock()
        self.records = []
        self.near_bytes = self.far_bytes = 0

    def _store(self, owner, name):
        value = getattr(owner, name)
        if value is None or isinstance(value, _StoredBlock) or not value.nbytes:
            return
        with _scratch_io():
            record = _StoredBlock(self.file, self.lock, value)
        self.records.append((owner, name, record))
        setattr(owner, name, record)

    def store_near(self, row):
        if row.u.nbytes <= BLOCK_READ_LIMIT:
            self._store(row, 'u')
            self.near_bytes += row.u.nbytes

    def store_far(self, row):
        size = row.u.nbytes + (0 if row.v is None else row.v.nbytes)
        if size <= BLOCK_READ_LIMIT:
            self._store(row, 'u')
            self._store(row, 'v')
            self.far_bytes += size

    @timed_stage('compressed_spool_write')
    def finish(self, operator):
        self.operator = operator
        for group in (operator.near, operator.dense_far, operator.far):
            for row in group:
                operator.checkpoint()
                self._store(row, 'u')
                self._store(row, 'v')
        self._store(operator, 'sample_values')
        with _scratch_io():
            self.file.flush()
            self.size = self.file.seek(0, 2)
        operator.evidence.update(spooled_bytes=self.size, streamed_near_bytes=self.near_bytes,
                                 streamed_far_bytes=self.far_bytes)
        self.resident_bytes = operator.resident_bytes = operator.bytes - self.size

    @timed_stage('compressed_spool_read')
    def load(self):
        from ghost_backend.compressed.runtime import hmatrix_storage_budget
        from ghost_backend.execution.memory import release_free_heap
        from ghost_backend.execution.memory_budget import admit_reload
        operator = self.operator
        try:
            if operator.bytes > hmatrix_storage_budget():
                raise MemoryError('TM reload exceeds hierarchical storage budget.')
            release_free_heap()
            remaining = self.size
            # Check the live reservation again as large reloads progress.
            since_check = 64 * 1024**2
            for owner, name, record in self.records:
                if since_check >= 64 * 1024**2:
                    admit_reload(remaining)
                    since_check = 0
                operator.checkpoint()
                setattr(owner, name, record.read())
                operator.resident_bytes += record.nbytes
                remaining -= record.nbytes
                since_check += record.nbytes
            del operator.resident_bytes
            return operator
        finally:
            self.close()

    def close(self):
        self.records.clear()
        with _scratch_io():
            self._cleanup()
