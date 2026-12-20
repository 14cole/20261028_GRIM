"""Build a compact report. Omit individual field values from published rows."""
from pathlib import Path
import sys,csv,statistics as st, json
from collections import defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent))
from campaign import *
import numpy as np

def metrics(row,ref):
    require((row['input_sha'],row['unknowns'],row['frequency'],row['case'])==
            (ref['input_sha'],ref['unknowns'],ref['frequency'],ref['case']),'mesh inputs differ')
    def fields(r):
        a=np.ascontiguousarray(r['values'],dtype=np.float64)
        require(a.shape==(361,4) and np.isfinite(a).all() and digest(a.tobytes())==r['field_sha'],'invalid fields')
        return a.view(np.complex128)
    x,y=fields(row),fields(ref)
    peak=abs(y).max(axis=0)
    require(np.all(peak>0),'unscorable reference')
    rel=abs(x-y)/peak
    strong=abs(y)/peak>=1e-4
    require(np.all(abs(x[strong])>0),'candidate has a zero in band')
    ratio=x[strong]/y[strong]
    return dict(vv=float(rel[:,0].max()),hh=float(rel[:,1].max()),
                db=float(np.abs(20*np.log10(abs(ratio))).max()),
                phase=float(abs(np.angle(ratio,deg=True)).max()),
                below80=int((~strong).sum()),weak=float(rel[~strong].max(initial=0)),
                exact=row['field_sha']==ref['field_sha'])

def write(path,records):
    with path.open('x',encoding='utf8',newline='') as f:
        csv.DictWriter(f,fieldnames=records[0],lineterminator='\n').writeheader()
        csv.DictWriter(f,fieldnames=records[0],lineterminator='\n').writerows(records)

def score(rows,out):
    out.mkdir(exist_ok=True)
    cells=[]
    groups=defaultdict(list)
    for (case,freq,rep,arm),data in rows.items():
        r=data['result']
        ref=rows[case,freq,rep,'C']['result']
        m=metrics(r,ref)
        stages=r['stages']
        x=dict(case=case,ghz=freq,rep=rep,arm=arm,n=r['unknowns'],backend=r['backend'],threads=r['threads'],
               gate=r['gate'],cond=r['cond'],seconds=r['seconds'],cpu=r['cpu'],peak=r['peak'],commit=r['commit'],
               assembly=stages.get('hmatrix_assembly',stages.get('operators')),factor=stages.get('factorization'),
               **m,input_sha=r['input_sha'],field_sha=r['field_sha'])
        for key in ('wall_s','peak_tree_rss_mib','peak_private_mib','min_ram_mib','min_commit_mib'):
            x[key]=data.get('resources',{}).get(key)
        cells.append(x)
        groups[case,freq,arm].append(x)
    write(out/'cells.csv',cells)
    summary=[]
    for (case,freq,arm),g in sorted(groups.items()):
        require(len(g)==3,'unmatched arm')
        def med(k):
            values=[x[k] for x in g]
            return None if None in values else st.median(values)
        summary.append(dict(case=case,ghz=freq,arm=arm,n=g[0]['n'],median=med('seconds'),low=min(x['seconds'] for x in g),
             high=max(x['seconds'] for x in g),assembly=med('assembly'),factor=med('factor'),peak=med('peak'),
             peak_commit=med('commit'),cold_wall=med('wall_s'),fail_gate=sum(not x['gate'] for x in g),
             channels=max(max(x['vv'],x['hh']) for x in g),identical=sum(x['exact'] for x in g),
             db=max(x['db'] for x in g),phase=max(x['phase'] for x in g)))
    write(out/'summary.csv',summary)
    for arm in sorted({x['arm'] for x in cells}):
        totals=[sum(x['seconds'] for x in cells if x['arm']==arm and x['rep']==k) for k in (1,2,3)]
        print(arm,'totals',*[round(v,3) for v in totals],'median',round(st.median(totals),3))

if __name__=='__main__':
    inp,group,dest=sys.argv[1:]
    inp=Path(inp)
    if group=='pilot':
        rows={(case,freq,rep,arm):dict(result=json.loads((inp/f'{case}-{rep}-{arm}.json').read_bytes()))
              for case,freq in CASES.items() for rep in (1,2,3) for arm in 'ABCD'}
    else:
        ident=digest(encode(restore(inp/'campaign.json')))
        rows={j:validate(restore(inp/f'{j[0]}-{j[1]:g}-{j[2]}-{j[3]}.json'),j,ident) for j in jobs(group)}
    score(rows,Path(dest))
