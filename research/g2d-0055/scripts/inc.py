"""Matched mesh, varied incidence count: warm-process stage times are avoided; one fresh process per point."""
import sys,os,json,run,numpy as np
n=int(sys.argv[4]);F,m,w=run.call(sys.argv[1],float(sys.argv[2]),'compressed',int(sys.argv[5]),float(sys.argv[3]),angles=list(np.linspace(0,360,n)))
st=m['runtime_profile']['stage_seconds'];print(json.dumps(dict(case=sys.argv[1],arm=os.path.basename(os.environ['GHOST_ROOT']),angles=n,N=m['dense_largest_system'],wall=round(w,2),asm=round(st['hmatrix_assembly'],2),solve=round(st['rhs_compression'],2),peak=m['runtime_profile']['sampled_peak_process_rss_bytes']>>20)))
