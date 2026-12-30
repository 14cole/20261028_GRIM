"""Repeat the previous full-size cuts on 41aabfea, without changing the mesh."""
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'PO_REVIEW_6/R7'))
import po
po.long.HERE = HERE
po.run(3, sys.argv[1])
