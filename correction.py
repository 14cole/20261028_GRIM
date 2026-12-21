"""Extra one-pass residual experiment after reconstruction, diagnostic only. No selector."""
import time
from decompose import *
import decompose
from panel import errors
decompose.MODES=('weighted','both')
assert CASE=='contrast'

def replay(tag,folder):
    sys.path.insert(0,str(ROOT/'base'))
    from ghost_backend.linalg import sweep
    original=sweep.solve
    before=[]
    def extra(factor,rhs,*args,**kwargs):
        x=original(factor,rhs,*args,**kwargs)
        assert np.isfinite(x).all()
        start=time.perf_counter()
        r=rhs-factor.a.matmul(x)
        delta=factor.inverse(r)
        y=x+delta
        seconds=time.perf_counter()-start
        assert np.isfinite(y).all()
        before.append(dict(x=audit.digest(x),seconds=seconds,ncols=rhs.shape[1]))
        return y
    if tag!='ref':sweep.solve=extra
    result=solve(tag,folder)
    result['before']=before
    return result

def compare():
    controls={v['tag']:v['sample'] for v in read('extra-contrast.gz')}
    with tempfile.TemporaryDirectory() as folder, open('correction.gz','xb') as out:
        for tag in decompose.MODES+('ref',):
            ans=json.loads(subprocess.check_output([sys.executable,'-B',__file__,tag,folder],text=True))
            old=controls[tag if tag=='ref' else tag+'0']
            assert match(ans,old,'mesh scene n backend quality rhs condition seeds')
            assert len(ans['batches'])==len(old['batches']) and all(match(x,y,'b shape') for x,y in zip(ans['batches'],old['batches']))
            rec=dict(tag=tag,sample=ans)
            if tag=='ref':
                assert match(ans,old,'fields')
                get=lambda t:np.load(Path(folder)/(t+'.npy'),allow_pickle=False)
                rec['fields']={t:errors(get(t),get(tag)) for t in decompose.MODES}
                print(rec['fields'],flush=True)
            else:
                assert [x['x'] for x in ans['before']]==[x['x'] for x in old['batches']]
                print(tag,sum(x['seconds'] for x in ans['before']),flush=True)
            emit(out,rec)
if __name__=='__main__':
    if len(sys.argv)>1:print(json.dumps(replay(sys.argv[1],Path(sys.argv[2])),allow_nan=False))
    else:compare()
