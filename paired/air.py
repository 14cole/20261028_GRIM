"""Additional diagnostic. Resolve filled minus air only where both references pass again."""
import pair,score
from lips import lips, cases, here, patch, np, Unmatched, pols, verify, json
cases.update(score.cases)
jobs=[('A',3),('B',1),('B',1.85),('B',1.93),('B',2),('C',2.5),('D',3),('E',3),('F',10)]
def run(t,f,cap,sub=32,unit='meters',bare=False):
    native=pair.drawing
    def draw(tag,filled,unit):
        if filled:return native(tag,True,unit)
        if bare:
            raw=native(tag,True,unit)
            return raw.split('Segment: side1')[0]+raw.split('properties: 4 0 0 1 0\n')[1]
        return native(tag,True,unit).split('Dielectrics:')[0]+'Dielectrics:\n1 1.0 0 1 0\n'
    def shared(panels):
        return [p for p in panels if not bare or p.seg_type!=3]
    def edges(panels):
        return np.array([np.r_[p.p0,p.p1] for p in shared(panels)])
    def master(panels):
        groups={}
        for p in shared(panels):
            group=groups.setdefault(p.primitive_key,[p.p0])
            if not np.array_equal(group[-1],p.p0):raise Unmatched('broken chain')
            group.append(p.p1)
        x={tuple(np.r_[v[0],v[-1]]):np.asarray(v) for v in groups.values()}
        if len(x)!=(8 if bare else 9):raise Unmatched('unexpected primitive count')
        return x
    directory='air'+str(sub)+('_bare' if bare else '')
    dst=score.file(t,f,directory,'match',cap,unit=unit)
    if dst.exists():return dst
    with patch.object(pair,'drawing',draw),patch.object(pair,'exterior',edges),patch.object(pair,'master_map',master):
        lips(t,f,sub,cap,unit=unit,directory=directory)
    return dst
def compare(path):
    m=json.loads(path.read_text())
    if 'match' not in m:return []
    t,f=m['tag'],m['f']
    a=here/'extra' if t=='F' else here/'fem'/'out'
    b=here/'extra' if t=='F' else here/'boundary'
    def sem(c):
        d=np.load(a/f'{t}_{f:g}_{c}.npz')
        return d['filled']-d['empty'],d['plain']
    def bem(c):
        d=np.load(b/f'{t}_{f:g}_{c}.npy')
        return d[0]-d[1]
    u,_=sem(54);v,p=sem(64);x=bem(160);y=bem(320)
    db=score.db
    ok=score.valid(u,v,.01)&score.valid(x,y,.005)&(abs(db(y/v))<=.2)
    obs=np.load(path.with_suffix('.npz'))
    verify(obs['match_edges'],obs['fill_edges'])
    z=obs['match_diff']
    rows=[]
    for i,pol in enumerate(pols):
        mask=ok[i]
        if not np.any(mask):continue
        err=db(z[i]/v[i])
        k=np.argmax(np.where(mask,abs(err),-1))
        pk=max(abs(v[i]))
        rows.append(dict(path=str(path.relative_to(here)),tag=t,f=f,pol=pol,gate=m['match']['signal_check'],
            resolved=int(sum(mask)),n=len(mask),bad=int(sum(mask&(abs(err)>3))),worst_angle=obs['angles'][k],
            error_db=err[k],ref_B=abs(v[i,k]),result_B=abs(z[i,k]),mag_pct=100*abs(abs(z[i,k])-abs(v[i,k]))/pk,
            depth_db=-db(v[i,k]/pk),peak_to_panel_db=db(pk/max(abs(p[i]))),sem_db=max(abs(db(u[i,mask]/v[i,mask]))),
            bem_db=max(abs(db(x[i,mask]/y[i,mask]))),cross_db=max(abs(db(v[i,mask]/y[i,mask])))))
    return rows
if __name__=='__main__':
    rows=[]
    for t,f in jobs:
        cap=json.loads(score.selected(t,f,'lip32').read_text())['cap']
        path=run(t,f,cap)
        bare='match' not in json.loads(path.read_text())
        if bare:path=run(t,f,cap,bare=True)
        result=compare(path)
        rows+=result
        print('diagnostic',t,f,[(r['pol'],r['gate'],r['resolved'],round(r['error_db'],4)) for r in result],flush=True)
        if any(r['bad'] for r in result):
            rows+=compare(run(t,f,cap,32,'inches',bare))
            rows+=compare(run(t,f,cap,128,'meters',bare))
        score.save('air',rows)
