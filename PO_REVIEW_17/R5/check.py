from pathlib import Path
import sys
FOLDER=Path(__file__).resolve().parent
sys.path.insert(0,str(FOLDER.parent/'R1'))
from metrics import run
if __name__=='__main__':run(FOLDER,['base','higher','direct'],sys.argv[1:]==['generate'])
