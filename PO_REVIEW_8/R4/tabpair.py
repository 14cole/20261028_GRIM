"""Independent process peak and elapsed cost for the same pair of frequencies."""
from pathlib import Path
import sys,inspect
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_6/R7'))
import po
po.long.HERE=HERE
src=inspect.getsource(po.run).replace('[3.,5.,10.]','[3.,5.]')
exec(src,vars(po))
po.run(3,sys.argv[1])
