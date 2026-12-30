from run import *
if __name__=='__main__':
    # Preflight process boundaries and archive paths. Broadcast a single result only here.
    ans=parallel('small',np.array([0,100,199]))
    b=extract(ans,[0,100,199])
    print('merged',b.shape)
    write_trial(ans,np.repeat(b[:1],200,axis=0))
    with tempfile.TemporaryDirectory(dir=here) as tmp:
        dest=Path(tmp)/'test.grim'
        export_solver_result(ans,str(dest))
        with np.load(dest,allow_pickle=False) as raw:
            print('Saved',raw['rcs_complex'].shape,raw['polarizations'],raw['rcs_complex'][0,0,0],b[0,0])
