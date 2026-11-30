import argparse,json,time,resource
from pathlib import Path
import numpy as np
from mfs import ANGLES,solve
p=argparse.ArgumentParser()
p.add_argument('geometry', choices=('pair','close','coated','thin','polygon','ellipse','ellipse-64','ellipse-128','slender15','ellipse15','w1','w2','w3','w4'))
p.add_argument('count',type=int)
p.add_argument('offset',type=float)
p.add_argument('output',type=Path)
p.add_argument('--placement',default='radial',choices=('radial','confocal'))
args=p.parse_args()
start=time.perf_counter()
fields,quality=solve(args.geometry,args.count,args.offset,args.placement)
np.savez_compressed(args.output.with_suffix('.npz'),angles=ANGLES,**fields)
args.output.with_suffix('.json').write_text(json.dumps(dict(geometry=args.geometry,
    placement=args.placement,sources_per_contour_requested=args.count,offset=args.offset,quality=quality,
    wall_s=time.perf_counter()-start,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
),indent=2)+'\n')
