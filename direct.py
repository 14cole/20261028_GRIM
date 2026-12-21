"""Challenge angular attribution for contrast, one fit seed. Direct compressed RHS vs dense."""
from decompose import *
import decompose
from panel import errors
decompose.MODES=('weighted','both')
assert CASE=='contrast'
def direct(tag,folder):
    sys.path.insert(0,str(ROOT/'base'))
    from ghost_backend.execution import options
    prior=options.automatic_options
    options.automatic_options=lambda cap:dict(prior(cap),rhs_compression='off')
    return solve(tag,folder)

def compare():
    controls={v['tag']:v['sample'] for v in read('extra-contrast.gz')}
    with tempfile.TemporaryDirectory() as folder, open('direct.gz','xb') as f:
        for tag in decompose.MODES+('ref',):
            ans=json.loads(subprocess.check_output([sys.executable,'-B',__file__,tag,folder],text=True))
            old=controls[tag if tag=='ref' else tag+'0']
            for k in 'mesh scene n backend quality rhs condition seeds'.split():
                if ans[k]!=old[k]:print('changed',tag,k,ans[k],old[k],flush=True)
            assert match(ans,old,'mesh scene n backend quality')
            assert len(ans['batches'])==len(old['batches']) and all(match(x,y,'b shape') for x,y in zip(ans['batches'],old['batches']))
            rec=dict(tag=tag,sample=ans)
            if tag=='ref':
                assert match(ans,old,'fields')
                get=lambda t:np.load(Path(folder)/(t+'.npy'),allow_pickle=False)
                rec['fields']={t:errors(get(t),get(tag)) for t in decompose.MODES}
                print(rec['fields'],flush=True)
            else:
                assert len(ans['factors'])==len(old['factors'])==2
                for x,y in zip(ans['factors'],old['factors']):
                    changes=[k for k in x if x[k]!=y[k]]
                    print('factor differences',changes,flush=True)
            emit(f,rec)
            print(tag,ans['fields'][:12],flush=True)
if __name__=='__main__':
    if len(sys.argv)>1:print(json.dumps(direct(sys.argv[1],Path(sys.argv[2])),allow_nan=False))
    else:compare()
