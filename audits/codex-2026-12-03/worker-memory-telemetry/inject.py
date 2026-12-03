"""Top-level picklable target used by the real spawn pool. No scheduler logic is replaced."""
import json
import os
from pathlib import Path

TARGET = 2.45
MESSAGE = "validation: injected worker RAM deferral 85b3, frequency 2.45 GHz"


def instrumented_compute(payload):
    from unittest.mock import patch
    from ghost_backend.execution import frequency_sweep
    from ghost_backend.twod import solver

    solve = getattr(solver, payload["solver"])
    frequency = payload["frequency"]
    root = Path(os.environ["GHOST_TELEMETRY_PROBE_DIR"])
    assert os.getpid() != int(os.environ["GHOST_TELEMETRY_PARENT"])
    refused = os.environ["GHOST_TELEMETRY_FAULT"] == "yes" and frequency == TARGET
    record = {"pid": os.getpid(), "frequency": frequency, "injected": refused}

    def numerical_entry(**arguments):
        assert arguments["frequencies_ghz"] == [frequency]
        record["entered_numerical_dispatch"] = True
        if refused:
            raise MemoryError(MESSAGE)
        result = solve(**arguments)
        record["gate"] = result["metadata"]["quality_gate"]["passed"]
        return result

    try:
        with patch.object(solver, payload["solver"], numerical_entry):
            return frequency_sweep._compute(payload)
    finally:
        (root / ("worker-%.2f.json" % frequency)).write_text(json.dumps(record))
