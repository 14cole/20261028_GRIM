from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R4'))
from metrics18 import report
if __name__=='__main__':
    from profile18 import check
    check()
    report(HERE,'C',sys.argv[1:]==['generate'])
