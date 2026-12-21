"""Dense-only mesh ladder independent of fit and inverse. Keep only final comparisons."""
from pathlib import Path
import json,sys,subprocess,tempfile,gzip

if len(sys.argv)==5:
    from study import cases,run
    _,name,mul,degree,dest=sys.argv
    desc=cases[name].split(',')
    desc[0]=str(int(desc[0])*int(mul))
    desc[5]=degree
    cases[name]=','.join(desc)
    run(name,'dense','audit',dest,0)
else:
    import numpy as np
    from validate import compare
    name=sys.argv[1]
    out=Path(sys.argv[2])
    rows=[]
    methods=[(1,1),(2,1),(4,1),(1,2)]
    results={}
    for i,p in methods:
        with tempfile.TemporaryDirectory() as tmp:
            r=json.loads(subprocess.check_output([sys.executable,__file__,name,str(i),str(p),tmp],text=True))
            results[(i,p)]=np.load(Path(tmp)/'fields.npy')
            if (i,p)!=(1,1):
                r['from_base']=compare(results[(i,p)],results[(1,1)])
                r['from_fine']=compare(results[(i,p)],results[(2,1)])
            if p==2:r['from_finest']=compare(results[(i,p)],results[(4,1)])
            print(name,r['n'],p,r['gates'],r['condition'],r.get('from_fine',{}).get('field'),flush=True)
            rows.append(r)
    with out.open('xb') as f:
        f.write(gzip.compress((''.join(json.dumps(q,separators=(',',':'),allow_nan=False)+'\n' for q in rows)).encode(),mtime=0))
