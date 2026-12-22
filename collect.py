"""Recheck stored fields and freeze small evidence records. No numerical arrays published."""
from job import trial,D
import json,numpy as np,platform,hashlib,sys,subprocess
dst=D/'results'
rows=[]; rerun=[]
sys.path.insert(0,str(D))
from repeat import replace
partial='--partial' in sys.argv
def fields(path):
    dat=json.loads(path.read_bytes())
    v=np.load(path.with_suffix('.npy'),allow_pickle=False)
    assert v.shape==(361,2) and np.isfinite(v).all() and trial.sha(v)==dat['fields']
    return v
for p in sorted((D/'work').glob('*/*.json')):
    if p.name=='direct.json' or p.stem.startswith('guard') or p.name=='timeprof.json':continue
    if partial and p.name.startswith('time') and not p.with_suffix('.wall').exists():continue
    m=json.loads(p.read_bytes())
    assert m['key']==p.parent.name and m['tag']==p.stem
    if m['tag'].startswith('time'):
        m['wall']=float(p.with_suffix('.wall').read_text())
        m['started_ns']=p.with_suffix('.wall').stat().st_mtime_ns-int(m['wall']*1e9)
    else:
        z=fields(p)
        for tag,test in m.get('comparisons',{}).items():
            other=fields(p.with_name(tag+'.json'))
            assert trial.compare(other,z)==test
    if m['tag'].startswith('timecompressed') and replace(m['key'],int(m['tag'][-1])):
        q=D/'repeat'/m['key']/p.name
        if q.with_suffix('.wall').exists():
            r=json.loads(q.read_bytes())
            for k in ['key','tag','rep','n','fields','backend','method','scene','quality','threads','seeds']:
                assert m[k]==r[k],(k,m['key'],m['tag'])
            r['wall']=float(q.with_suffix('.wall').read_text())
            r['started_ns']=q.with_suffix('.wall').stat().st_mtime_ns-int(r['wall']*1e9)
            rerun.append(m)
            m=dict(r,replayed=True)
        elif not partial and '--clean' not in sys.argv:raise ValueError(q)
    rows.append(m)
if rerun or not partial:
    (dst/'excluded.json').write_text(json.dumps(rerun,separators=(',',':'),allow_nan=False)+'\n')

print(len(rows),'records')
(dst/'observations.json').write_text(json.dumps(rows,allow_nan=False,separators=(',',':'))+'\n')
files=[D/'libpanels.so',D.parent/'pilot'/'libmoments.so',D.parent/'pilot'/'radial.py',D.parent/'pilot'/'moments.c']
host=dict(python=platform.python_version(),arch=platform.machine(),numpy=np.__version__,scipy=__import__('scipy').__version__,
          cc=subprocess.check_output(['gcc','--version'],text=True).splitlines()[0],
          hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
(dst/'host.json').write_text(json.dumps(host,indent=2)+'\n')
