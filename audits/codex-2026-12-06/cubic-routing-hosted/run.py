"""Run one certified job with its independently sampled process-tree footprint and same-mesh checks."""
from pathlib import Path
import hashlib, json, os, platform, subprocess, sys

import numpy as np
import psutil, scipy

d=Path(__file__).resolve().parent
out=Path('results',os.environ.get('SUBJECT','stock')).resolve()
out.mkdir(parents=True,exist_ok=True)
p=Path(os.environ.get('SUBJECT','stock')).resolve()
shape,grant,mode=sys.argv[1:]
reference={'strip':'strip382_13','pentagon':'pent500_13','chevron':'chev410_6'}[shape]
geom=d/(shape+'.geo')
commit=subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD'],text=True).strip()
host=dict(product=commit,geometry=shape,sha256=hashlib.sha256(geom.read_bytes()).hexdigest(),grant_GiB=float(grant),host=platform.platform(),
          cpus=psutil.cpu_count(),physical_cpus=psutil.cpu_count(logical=False),physical_total=psutil.virtual_memory().total,
          python=sys.version,numpy=np.__version__,scipy=scipy.__version__)
(out/'host.json').write_text(json.dumps(host,indent=2))
case=out/'case'
ghz={'strip':'382','pentagon':'500','chevron':'410'}[shape]
subprocess.run([sys.executable,str(d/'measure.py'),str(case),sys.executable,str(d/'cert.py'),str(p),str(geom),ghz,str(case),'--budget',grant,'--mode',mode],check=True)
r=json.loads(case.with_suffix('.json').read_text())
ref=json.loads((d/(reference+'.json')).read_text())
summary={k:r.get(k) for k in ('outcome','message','panel_count','linear_node_count','polynomial_degree','quality_gate','mesh_convergence_certified')}
if summary['outcome']=='published' and not os.environ.get('FREQUENCIES'):
    same=all(r.get(k)==ref.get(k) for k in ('panel_count','linear_node_count','polynomial_degree'))
    summary['reference_mesh_counts_match']=same
    if same:
        with np.load(case.with_suffix('.npz')) as a,np.load(d/(reference+'.npz')) as b:
            assert all(a[k].shape==b[k].shape==(180,) for k in ('TE','TM'))
            summary['max_errors']={k:float(np.max(np.abs(a[k]-b[k]))/np.max(np.abs(b[k]))) for k in ('TE','TM')}
cost=json.loads(case.with_suffix('.external.json').read_text())
summary['tree_peak_gib']=cost['peak_tree_bytes']/2**30
summary['seconds']=cost['seconds']
(out/'summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary))
