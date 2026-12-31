from pathlib import Path
import sys
FOLDER=Path(__file__).resolve().parent
sys.path.insert(0,str(FOLDER.parent/'R1'))
import metrics
from agreement import agreement
if __name__=='__main__':
    metrics.STAGES.update({key:FOLDER/key for key in ['cycle','local']})
    metrics.run(FOLDER,['base','higher','cycle','local'],sys.argv[1:]==['generate'])
    agreement(FOLDER,sys.argv[1:]==["generate"])
