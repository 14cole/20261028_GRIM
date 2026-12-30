from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R5'))
from compare import run,a
if __name__=='__main__':
    import numpy as np
    with np.load(HERE/"span24.npz") as s, np.load(HERE.parent/"R2/n56.npz") as b:
        np.testing.assert_array_equal(s["bare"],b["bare"])
        np.testing.assert_array_equal(s["rule"],[2,4,6])
        assert s["drive_order"]==4
    run(HERE,'span24.npz','S24',a.stream.make(32,24,56),'generate' in sys.argv[1:])
