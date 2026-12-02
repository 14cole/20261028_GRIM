from unittest.mock import patch
from observers import event, measured_compute as measured_worker


def trace_worker(payload):
    from ghost_backend.compressed import runtime
    original=runtime.admit_tile_fallback
    def observed(oracle,coords,reason):
        if reason:
            event(event="hierarchical_to_tile",frequency=payload["frequency"],
                  provider=type(oracle).__name__,dimension=oracle.n,reason=str(reason))
        return original(oracle,coords,reason)
    with patch.object(runtime,"admit_tile_fallback",observed):
        return measured_worker(payload)
