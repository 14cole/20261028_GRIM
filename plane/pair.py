"""A threshold ablation in this process only. Same fields, same density."""
import sys
from unittest.mock import patch
from ghost_backend.twod import adaptive_geometry as ag
from seam import report
with patch.object(ag,'SMALL_REFERENCE_PANELS',514):
    report(float(sys.argv[1]),'both_full')
