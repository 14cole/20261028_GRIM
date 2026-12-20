"""High-contrast controls. Compare identical algebraic paths, then audit against the dense matrix."""
from pathlib import Path
import os,sys,subprocess,tempfile,json,hashlib
import numpy as np
from unittest.mock import patch
def geometry(core):
    # G2D-0020 'grain', n=260, fixed geometry on both interfaces.
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
    t=-2*np.pi*np.arange(260)/260
    def curve(r,skew,offset=(0.,0.),theta=0.):
        a=t+theta
        s=1+skew*(np.cos(3*a+.6)+.41*np.sin(5*a-.2))
        return offset+np.column_stack([r*np.cos(t)*s,r*np.sin(t)*s])@np.array([[1.,.13],[.07,.824]])
    lines=['Title: grain']
    for i,(tag,xy) in enumerate([('3 1 0 1 0',curve(.145,.126)),('5 1 0 1 2',curve(.052,.08,(.028,-.017),1.4))]):
        lines+=['Segment: interface'+str(i),'properties: '+tag]
        for p,q in zip(xy,np.roll(xy,-1,axis=0)):
            lines.append(' '.join('%.16g'%v for v in (*p,*q)))
    lines+=['','IBCS_Resistances:','','Dielectrics:','1 3.4 -0.08 1 0',f'2 {core} 0 1 0','']
    return build_geometry_snapshot(*parse_geometry('\n'.join(lines)))

def digest(z):return hashlib.sha256(z.tobytes()).hexdigest()
def run(case,tree,method,root,frequency):
    from run import solver, automatic_options, execution_scope, compact_samples
    from ghost_backend.linalg import sweep
    from validate import compare
    root=Path(root)
    data=geometry(case)
    opts=dict(automatic_options(4.),assembly_threads=1,blas_threads=1,basis_order=1,
              mesh_strategy='global',factorization=method,angle_batch_size=256,
              rhs_compression='off' if method=='dense' else 'auto',dense_residual_storage='auto')
    reference=tree=='BASE' and method=='dense'
    records=[]
    original=sweep.solve
    def capture(factor,b,*args,**kwargs):
        before=b.copy()
        x=original(factor,b,*args,**kwargs)
        k=len(records)
        info=dict(columns=b.shape[1],rhs=digest(before),solution=digest(x))
        if method=='dense':info['matrix']=digest(factor.a)
        if reference:
            for arm in ('BASE','B'):
                for mode in ('compressed','automatic','dense'):
                    if (arm,mode)==('BASE','dense'):
                        z=x
                    else:
                        with np.load(root/f'{arm}-{mode}-{k}.npz') as sample:
                            assert np.array_equal(sample['b'],before)
                            z=sample['x']
                    ph,eq=factor.backward_errors_by_column(z,before,before-factor.a@z)
                    info[arm+'-'+mode]=[float(max(ph)),float(max(eq)),int(sum(ph>1e-12)),int(sum(eq>1e-12))]
        else:
            np.savez(root/f'{tree}-{method}-{k}.npz',b=before,x=x)
        records.append(info)
        return x
    with execution_scope(opts,limit_blas=True),compact_samples(),patch.object(sweep,'solve',capture):
        sol=solver(data,[frequency],list(range(361)),geometry_units='meters',compute_condition_number=True,strict_quality_gate=False)
    meta=sol['metadata']
    z=np.array([complex(s['rcs_amp_real'],s['rcs_amp_imag']) for s in sol['samples']]).reshape(361,2)
    assert np.isfinite(z).all() and meta['dense_largest_system']==1040 and sum(r['columns'] for r in records)==722
    info=dict(case=case,frequency=frequency,tree=tree,method=method,backend=meta['linear_backend'],gate=meta['quality_gate']['passed'],
              condition=meta['condition_est_max'],n=meta['dense_largest_system'],fields_sha=digest(z),blocks=records)
    if not reference:np.save(root/f'{tree}-{method}.npy',z)
    else:
        info['audit']={p.stem:compare(np.load(p),z) for p in sorted(root.glob('*.npy'))}
    (root/f'{tree}-{method}.json').write_text(json.dumps(info,allow_nan=False))

def main(frequency):
    studies=[]
    for case in [100,400]:
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            for arm in ('B','BASE'):
                for mode in ('automatic','compressed','dense'):
                    g=os.environ[arm]
                    env=dict(os.environ,G=g,PYTHONPATH=g+os.pathsep+str(Path(__file__).resolve().parent))
                    subprocess.run([sys.executable,'-B',__file__,str(case),arm,mode,temp,str(frequency)],env=env,check=True)
            rec={p.stem:json.loads(p.read_bytes()) for p in sorted(root.glob('*.json'))}
            ref=rec['BASE-dense']
            for mode in ['dense','automatic','compressed']:
                a,b=[rec[x+'-'+mode] for x in ('BASE','B')]
                assert a['fields_sha']==b['fields_sha'] and a['backend']==b['backend']
                for x,y in zip(a['blocks'],b['blocks'],strict=True):
                    assert all(x[k]==v for k,v in y.items())
                risk=ref['audit']['B-'+mode]
                print(case,mode,b['backend'],risk['field'],risk['over'],sum(k['B-'+mode][3] for k in ref['blocks']),flush=True)
            studies.append(rec)
    dest='high-contrast' if frequency==1. else 'high-contrast-113'
    Path('tables/'+dest+'.json').write_text(json.dumps(studies,allow_nan=False)+'\n')
if __name__=='__main__':
    if len(sys.argv)==1:
        main(1.)
        main(1.13)
    elif sys.argv[1]=='audit113':main(1.13)
    else:run(int(sys.argv[1]),*sys.argv[2:-1],float(sys.argv[-1]))
