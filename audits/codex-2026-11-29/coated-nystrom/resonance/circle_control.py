"""Vacuum interface has no physical scattering: evaluate exact rectangular and circular checks."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scan import outer,angles,mode_frequency
import coated

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"analytic"))
from coated_reference import bare_fields

pp=argparse.ArgumentParser(description=__doc__)
pp.add_argument("core_sides",type=int)
pp.add_argument("--depth",type=int,default=4)
pp.add_argument("--ratios",nargs="+",type=float,default=[.98,1.,1.02])
args=pp.parse_args()
center=np.array([-.004,.002]);radius=.025
t=2*np.pi*np.arange(args.core_sides)/args.core_sides
core=center+radius*np.stack([np.cos(t),np.sin(t)],axis=1)
out=here/"results"
for ratio in args.ratios:
    f=mode_frequency("outer",1.)*ratio
    r=coated.solve(outer,core,f,1.,1.,angles,order=(5,4),depth=(args.depth,0),near_order=32,heldout=True)
    # Exact PEC bare cylinder in vacuum, no shell. Polygon faceting is tested by increasing the side count.
    truth=bare_fields(f*1e9,radius,radius,1.,1.,angles,center)
    key=f"circle_n{args.core_sides}_outer_r{ratio:g}_d{args.depth}"
    values=dict(angle=angles)
    errs={}
    for pol in ("TE","TM"):
        errs[pol]=float(np.max(abs(r["fields"][pol]-truth[pol]))/np.max(abs(truth[pol])))
        values[pol],values["exact_"+pol]=r["fields"][pol],truth[pol]
    np.savez_compressed(out/(key+".npz"),**values)
    (out/(key+".json")).write_text(json.dumps(dict(freq=f,ratio=ratio,
        ncore=args.core_sides,rel_peak_field_error=errs,diagnostics=r["diagnostics"]),indent=2)+"\n")
    print(key,errs,flush=True)
