"""Read phase-preserving fields and check all FEM reference/control comparisons."""
from pathlib import Path
import json
import numpy as np
from scipy import special
root=Path(__file__).resolve().parent
pols=('TE','TM')
def load(path,angles=None):
    with np.load(path) as a:
        if path.suffix=='.grim':
            assert a['polarizations'].tolist()==['VV','HH']
            if angles is not None:np.testing.assert_array_equal(a['azimuths'].ravel(),angles)
            fields={p:a['rcs_complex'][:,0,0,i] for i,p in enumerate(pols)}
        else:
            for key in ('angles','angles_deg'):
                if angles is not None and key in a:np.testing.assert_array_equal(a[key],angles)
            fields={p:a[p] for p in pols}
    assert all(v.shape==(180,) and np.isfinite(v).all() for v in fields.values())
    return fields
def measure(a,b):
    return {p:float(max(abs(a[p]-b[p]))/max(abs(b[p]))) for p in pols}
def disk(fghz,center,r,ang):
    phi=np.deg2rad(ang);k=2*np.pi*fghz*1e9/299792458.;x=k*r;m=np.arange(-42,43)
    phase=np.exp(2j*k*(center[0]*np.cos(phi)+center[1]*np.sin(phi)))
    return {p:4j*phase*np.sum((-1.)**m*(special.jvp(m,x)/special.h2vp(m,x) if p=='TE' else special.jv(m,x)/special.hankel2(m,x))) for p in pols}

def main():
    summary={};by_case={};caps={}
    for f in sorted((root/'results').glob('*.npz')):
        tag=f.stem
        if tag.startswith('airfoil'):
            ang=np.arange(-90,90);case=tag.split('-')[0]
            ref=load(root/'references'/(case+'.grim'),ang)
        else:
            ang=np.arange(0,360,2)
            if tag.startswith('cylinder'):case='analytic-cylinder';ref=disk(5,(.009,-.004),.018,ang)
            elif tag.startswith('transparent'):case='zero';ref=None
            elif tag.startswith('square'):
                case=tag.split('-')[0];offset='0.0001' if case=='squaredetuned' else '0'
                ref=load(root/'references'/('square_'+offset+'_12_16.npz'),ang)
            elif tag.startswith('twin'):case='twin';ref=load(root/'references/twin5_12_16.npz',ang)
            else:case='-'.join(tag.split('-')[:2]);ref=load(root/'references'/('ref_'+case.split('-')[1]+'_8_12.npz'),ang)
        rec=json.loads(f.with_suffix('.json').read_text())
        val=load(f,ang)
        by_case[tag]=val
        row={'case':case,'error':measure(val,ref) if ref is not None else {p:float(max(abs(val[p]))) for p in pols},
             'dofs':rec['unknowns'],'seconds':rec['wall_s'],'mib':rec['peak_MiB']}
        if rec.get('gap_geometry'):
            row['gap']=rec['gap_geometry'];row['flux_check']={p:rec['details'][p]['local_gap_checks'] for p in pols}
        summary[tag]=row
    for f in sorted((root/'results').glob('*.host.json')):
        caps[f.name]=json.loads(f.read_text())
    refinement={}
    for case in ('held-3','held-star','held-near','twin'):
        previous=None
        for level in ('p3-a4-d3','p3-a6-d5','p4-a6-d5','p4-a8-d8','p4-a12-d10'):
            key=case+'-'+level
            if previous:
                refinement[previous+' -> '+key]=measure(by_case[previous],by_case[key])
            previous=key
        assert max(summary[previous]['error'].values())<1e-5
    for tag in sorted(by_case):
        if tag.startswith('airfoil'):
            others=[other for other in by_case if other<tag and other.split('-')[0]==tag.split('-')[0]]
            for o in others:refinement[o+' -> '+tag]=measure(by_case[o],by_case[tag])
    for pol in pols:
        e=[summary['cylinder'+str(n)]['error'][pol] for n in (32,64,128)]
        assert e[2]<e[1]<e[0]
    assert max(summary['transparent-fine']['error'].values())<max(summary['transparent']['error'].values())
    (root/'summary.json').write_text(json.dumps({'rows':summary,'refinement':refinement,'caps':caps},indent=2)+'\n')
    for key,rec in summary.items():print(key,rec['dofs'],rec['error'])
if __name__=='__main__':main()
