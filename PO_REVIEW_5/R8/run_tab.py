"""Reuse the R6 driver in a new process with just the held-out geometry."""
from pathlib import Path
import sys
from target import configure

if __name__=='__main__':
    here=Path(__file__).resolve().parent
    sys.path.insert(0,str(here.parent/'R6'))
    import tab
    import geometry
    configure(geometry)
    tab.HERE=here
    tab.go('three',4,sys.argv[1])
