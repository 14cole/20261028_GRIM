"""One-thread reference with dense matrices from unmodified main, direct RHS and identical mesh settings."""
from pathlib import Path
from unittest.mock import patch
import json,os,sys
import numpy as np
from material import setup,solver,automatic_options,execution_scope,compact_samples
from ghost_backend.twod.preparation import sweep_mesh_scope
from ghost_backend.linalg import sweep

def compare(values,ref):
    peak=np.max(abs(ref),axis=0)
    assert np.all(peak>0) and np.isfinite(values).all()
    normalized=abs(values-ref)/peak
    strong=abs(ref)>=peak*1e-4
    ratio=values[strong]/ref[strong]
    return dict(field=normalized.max(axis=0).tolist(),over=int((normalized>1e-10).sum()),
                db=float(abs(20*np.log10(abs(ratio))).max()),phase=float(abs(np.angle(ratio,deg=True)).max()),
                low=int((~strong).sum()),low_error=float(normalized[~strong].max(initial=0.)))

def audit(case):
    root=Path(os.environ['CAPTURE'])
    rec=json.loads(Path('raw',case+'-audit.json').read_text())
    s,d,u=setup(rec['name'])
    if 'size' in rec['parameters']:
        for seg in s['segments']:seg['properties'][1]=rec['parameters']['size']
    settings=dict(automatic_options(6),assembly_threads=1,blas_threads=1,factorization='dense',
                  mesh_strategy='global',rhs_compression='off',angle_batch_size=256)
    captures=np.load(Path('raw',case+'-audit.npy'))
    fields={p.stem.split('-')[1]:np.load(p) for p in Path('raw').glob(case+'-*.npy')}
    fields['captured']=captures
    audits=[]
    original=sweep.solve
    for i,freq in enumerate(rec['f']):
        source=root/str(freq)
        marker=source/'complete'
        if marker.exists():source=source/marker.read_text()
        paths=sorted(source.glob('*.npz'))
        checks=[]
        def checked(factor,b,*a,**kw):
            y=original(factor,b,*a,**kw)
            # Consume the captured columns in order, also allowing a different batch width.
            inputs=[];sol=[];needed=b.shape[1]
            while needed:
                if not queue:
                    with np.load(paths.pop(0)) as batch:
                        queue.append((batch['b'],batch['x']))
                bb,xx=queue.pop()
                take=min(needed,xx.shape[1])
                inputs.append(bb[:,:take]);sol.append(xx[:,:take])
                needed-=take
                if take<xx.shape[1]:queue.append((bb[:,take:],xx[:,take:]))
            rhs=np.hstack(inputs)
            x=np.hstack(sol)
            np.testing.assert_allclose(b,rhs,atol=1e-18,rtol=1e-13)
            def errors(z):
                ph,eq=factor.backward_errors_by_column(z,b,b-factor.a@z)
                return [float(max(ph)),float(max(eq)),int((ph>1e-12).sum()),int((eq>1e-12).sum())]
            checks.append(dict(rows=len(x),columns=x.shape[1],rhs_delta=float(abs(b-rhs).max()),candidate=errors(x),reference=errors(y)))
            return y
        queue=[]
        with execution_scope(settings,limit_blas=True),compact_samples(),sweep_mesh_scope(rec['f']),patch.object(sweep,'solve',checked):
            res=solver(s,[freq],list(range(361)),geometry_units=u,material_base_dir=d,compute_condition_number=True,strict_quality_gate=False)
        expected=next(q['n'] for q in rec['finished'] if q['f']==freq)
        assert res['metadata']['dense_largest_system']==expected and sum(q['columns'] for q in checks)==722
        assert not queue and not paths
        values=np.array([complex(t['rcs_amp_real'],t['rcs_amp_imag']) for t in res['samples']]).reshape(361,2)
        out=dict(case=case,gate=bool(res['metadata']['quality_gate']['passed']),f=freq,n=expected,checks=checks,fields={name:compare(v[i],values) for name,v in fields.items()},
                 equal_capture=[name for name,v in fields.items() if np.array_equal(captures[i],v[i])])
        audits.append(out)
        print(case,freq,expected,round(max(j['candidate'][1] for j in checks)*1e14,2),out['fields']['captured']['field'],flush=True)
    Path('tables',case+os.getenv('LABEL','')+'-accuracy.json').write_text(json.dumps(audits,allow_nan=False)+'\n')
if __name__=='__main__':audit(sys.argv[1])
