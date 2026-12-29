from strip import A,here,np
def db(x):return 20*np.log10(abs(x))
for w in [100,200,500]:
    load=lambda tag,n:np.load(here/f'{tag}{w}_{n}.npy')
    hi=load('ref',10)
    lo=load('ref',8)
    top=max(abs(hi))
    assert max(abs(db(hi/lo)))<.02 and max(abs(lo/hi-1))<.002
    mag=lambda x:100*abs(abs(x)-abs(hi))/top
    bad=hi.copy()
    bad[abs(hi).argmax()]*=1.01
    assert max(mag(bad))>.5
    print(w,'reference last dB, rel, reflected, fault%',max(abs(db(hi/lo))),max(abs(lo/hi-1)),abs(hi[4]/hi[-2]-1),max(mag(bad)))
    for n in [12,20]:
        h=here/f'meters{w}_{n}.npy'
        if not h.exists():print('pending',h);continue
        v=load('meters',n)
        err=db(v/hi)
        i=abs(err).argmax()
        print(f'N={-n}: worst angle {A[i]:g}, got {abs(v[i]):.9g} expected {abs(hi[i]):.9g}, dB {err[i]:.8f} depth {-db(hi[i]/top):.6f} peak% {mag(v)[i]:.9f}, max% {max(mag(v)):.9f}, worst to 5° {max(abs(err[A<=5])):.8f}, mirror {abs(v[4]/v[-2]-1):.6g}, deepest {max(-db(hi/top)):.5f}')
        if w==100 and n==12:print('inches vs meters dB',max(abs(db(load('inches',n)/v))))
