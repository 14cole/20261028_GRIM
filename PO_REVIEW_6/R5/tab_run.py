"""Run normal file-to-file estimator on the same meshes and directions."""
import sys
from pathlib import Path
import vehicle as g
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'PO_REVIEW_5/R6'))
import tab
def run(key,n,method):
    tab.exterior,tab.AZ,tab.EL,tab.HERE=g.exterior,g.AZ,g.EL,here
    tab.go(key,n,method)
if __name__=='__main__':
    run(sys.argv[1],int(sys.argv[2]),sys.argv[3])
