"""Submitted code on the two independent whole-vehicle meshes."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_6/R5'))
import tab_run as driver
driver.here=HERE
driver.run(sys.argv[1],4,sys.argv[2])
