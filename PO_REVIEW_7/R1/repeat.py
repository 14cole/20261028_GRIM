"""Run all Round 6 slotted-body sequences on the current archived application."""
from pathlib import Path
import sys,os,csv
import numpy as np
OUT=Path(__file__).resolve().parent
PRIOR=OUT.parents[1]/'PO_REVIEW_6/R1'
sys.path.insert(0,str(PRIOR))
import solve as old
from rigs import jobs, slot,bodies,pod,origin,checks,AZ,m,db,radar_frame_basis
from solve import clock,elapsed,prepare,field

def run():
    old.HERE=OUT
    old.solve('stock')
    assert Path(m.__file__).resolve().is_relative_to(Path(os.environ['GRIM_ROOT']).resolve())
    single={}
    with (OUT/'single_timing.csv').open('w') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow('case triangles el_deg GHz cpu_s wall_s peak_MiB'.split())
        for name,t,el in [('pilot',slot(),9.),*bodies()]:
            start=clock()
            b=prepare(t)
            single[name]=field(b,el,[5.],b.edges_at([5.]))[:,0]
            w.writerow([name,len(t),el,5.,*elapsed(start)])
    np.savez_compressed(OUT/'single.npz',**single)
    origin()
if __name__=='__main__':run()
