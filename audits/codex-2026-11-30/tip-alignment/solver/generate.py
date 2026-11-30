"""Generate solver input variants and compare their literal physical boundary intervals."""
import json,sys
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'detector'))

def loops(text):
    bodies=[]
    for line in text.splitlines():
        if line.lower().startswith('segment:'):
            bodies.append([])
        elif len(line.split())==4:
            try:
                x=np.array([float(i) for i in line.split()]).reshape(2,2)
            except ValueError:continue
            bodies[-1].append(x)
    return [np.array(body) for body in bodies]

def partition(original, new):
    """Classify every subsegment by its parent side and verify undirected coverage."""
    if len(original)!=len(new):raise ValueError('Body count differs')
    edges=[(i,j,p,q) for i,body in enumerate(original) for j,(p,q) in enumerate(body)]
    pieces={(i,j):[] for i,j,_,_ in edges};new_owners=[]
    for body in new:
        owners=set()
        for v in body:
            matches=[]
            for i,j,p,q in edges:
                e=q-p;t=(v-p)@e/(e@e)
                if np.all(t>=-1e-10) and np.all(t<=1+1e-10) and np.max(np.linalg.norm(v-(p+t[:,None]*e),axis=1))<1e-12: matches.append((i,j,tuple(sorted(t))))
            if len(matches)!=1:raise ValueError(f'Parent match count {len(matches)}')
            i,j,ab=matches[0];owners.add(i);pieces[i,j].append(ab)
        if len(owners)!=1:raise ValueError('Broken body assignment')
        new_owners.append(owners.pop())
    if len(set(new_owners))!=len(original):raise ValueError('Duplicate body')
    cuts={}
    for key,segs in pieces.items():
        spans=np.array(sorted(segs)); assert len(spans) and np.all(spans[:,1]>spans[:,0]);np.testing.assert_allclose(spans[1:,0],spans[:-1,1],rtol=0,atol=1e-11);np.testing.assert_allclose([spans[0,0],spans[-1,1]],[0,1],rtol=0,atol=1e-11);cuts[key]=np.r_[0.,spans[:-1,1],1.]
    return cuts

def redistribute(original,cuts,mode):
    """Matched submitted-count controls; shift only the central facing split by +1.2 mm in y."""
    lines=['Title: matched twin redistribution']
    for i,body in enumerate(original):
        lines+=[f'Segment: outline {chr(65+i)}','properties: 2 1 0 0 0']
        for j,(p,q) in enumerate(body):
            e=q-p;ts=cuts[i,j].copy()
            if mode=='uniform':ts=np.linspace(0,1,len(ts))
            elif mode=='shift':
                projecting=sorted(set(float((pt-p)@e/(e@e)) for other in original if other is not body for pt in other[:,0] if (0.000001<np.linalg.norm(pt-(p+((pt-p)@e/(e@e))*e))<.001) and 1e-10<((pt-p)@e/(e@e))<1-1e-10))
                if projecting:
                    assert len(projecting)==1 and abs(e[0])<1e-12; t=projecting[0];assert min(abs(ts-t))<1e-10
                    ts=np.interp(ts,[0,t,1],[0,t+.0012/e[1],1])
            for a,b in zip(ts[:-1],ts[1:]):lines.append(' '.join(format(x,'.17g') for x in np.r_[p+a*e,p+b*e]))
    return '\n'.join(lines+['IBCS_Resistances:','','Dielectrics:',''])

def main():
    from facing import plan_geometry
    inputs=root/'inputs';plain=(inputs/'plain.geo').read_text();original=loops(plain);output={}
    for freq in (4.,4.4):
        for mode,enabled in [('auto',True),('no_projection',False)]:
            name=f'{mode}_{freq:g}';text,record=plan_geometry(plain,frequency_ghz=freq,ppw=12,layers=6,gap_max_m=.001,use_projections=enabled)
            (inputs/(name+'.geo')).write_text(text);cuts=partition(original,loops(text));output[name]=dict(submitted_by_physical_edge=[len(t)-1 for t in cuts.values()],detector=record)
            if enabled:
                for ctrl in ('shift','uniform'):
                    out=redistribute(original,cuts,ctrl); cc=partition(original,loops(out));assert all(len(t)==len(cuts[k]) for k,t in cc.items());cname=f'{ctrl}_{freq:g}';(inputs/(cname+'.geo')).write_text(out);output[cname]=dict(submitted_by_physical_edge=[len(t)-1 for t in cc.values()])
    for name in ('plain','frozen4'):
        c=partition(original,loops((inputs/(name+'.geo')).read_text()));output[name]=dict(submitted_by_physical_edge=[len(t)-1 for t in c.values()])
    (root/'partition.json').write_text(json.dumps(output,indent=1,default=str)+'\n')
if __name__=='__main__':main()
