"""Validate the changing-operator fixture against direct dense LU. Time the clean and replaying path separately."""
from live import *
import live
from validate import compare
from sample import meas
from ghost_backend.linalg.workspace import equilibrated_scaling_and_norm_1
tag,arm,triggered,work=sys.argv[1:]
is_audit=tag.startswith('audit')
path=Path(work)
isbi=tag.endswith('bi')
flag='rebuild' if triggered!='0' else 'none'
angle_count=40
def values(res):
 rows=res['samples']
 expected=240 if isbi else 80
 assert len(rows)==expected
 return np.asarray([complex(r['rcs_amp_real'],r['rcs_amp_imag'])for r in rows]).reshape((-1,2))
captured=[];out=[]
original=sweep.solve
def capture(f,b,*a,**kw):
 before=b.copy()
 x=original(f,b,*a,**kw)
 if arm=='dense' and len(captured)%4==0:np.save(path/f'A{len(captured)//4}.npy',f.a)
 captured.append((f,before,x.copy()))
 return x
solve=bi if isbi else mono
if arm=='dense':
 opts=dict(settings(),factorization='dense',rhs_compression='off')
 with execution_scope(opts,limit_blas=True),compact_samples(),patch.object(sweep,'solve',capture):
    r=solve(**parameters(isbi,[1.]))
 assert r['metadata']['quality_gate']['passed'] and len(captured)==8
 for i,(_,before,x) in enumerate(captured):np.save(path/f'b{i}.npy',before)
 np.save(path/('fields'+str(isbi)),values(r))
 print(tag,'dense',len(r['samples']),flush=True)
 sys.exit(0)
def result(**kw):
 r=solve(**kw)
 out.append(r)
 return r
with patch.object(live,'bi' if isbi else 'mono',result),patch.object(sweep,'solve',capture if is_audit else original):
 t=probe(isbi,cause=flag,trigger=int(triggered) or 2)
assert t['gate'] and not t['error'] and len(out)==1 and t['backend']=='cpu_hmatrix'
assert bool(t['changes'])==(triggered!='0')
info=dict(tag=tag,arm=arm,trigger=int(triggered),wall=t['wall'],peak=t['peak'],digest=t['fields'],condition=out[0]['metadata']['condition_est_max'])
if is_audit:
 info.update(compare(values(out[0]),np.load(path/('fields'+str(isbi)+'.npy'))))
 info['checks']=[]
 resultrows=captured[:4]+captured[-4:]
 for j,(f,b,x) in enumerate(resultrows):
    if j%4==0:
        A=np.load(path/f'A{j//4}.npy')
        sc=equilibrated_scaling_and_norm_1(A);norm=np.linalg.norm(A,np.inf)
    assert np.array_equal(np.load(path/f'b{j}.npy'),b)
    info['checks'].append(meas(x,b,b-A@x,sc,norm))
 assert sum(t[2]+t[3] for t in info['checks'])==0 and info['over']==0,info
print(tag,arm,round(t['wall'],2),t['fields'][:10],info.get('field'),flush=True)
with (D/(tag+'.json')).open('x')as f:json.dump(info,f,allow_nan=False)
