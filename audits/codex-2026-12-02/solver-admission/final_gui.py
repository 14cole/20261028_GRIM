"""Use unchanged GUI validation harness with one extra in-worker fallback observation."""
import sys
from pathlib import Path
from unittest.mock import patch
study=Path(__file__).resolve().parents[1]/"airfoil-frequency-concurrency"
sys.path.insert(0,str(study/"bench"))
import observers
import gui_sweep
from fallback_observer import trace_worker

if __name__=="__main__":
    with patch.object(observers,"measured_compute",trace_worker):
        gui_sweep.main()
