from t3_common import *
for tag,(f,l,r) in cases['cancel'].items():
    try:
        z=c.compute_stack_impedance(f,L(l),'pec')
        print(tag,abs((z-z0)/(z+z0)-complex(r)))
    except Exception as e: print(tag,e)
for tag,setup in cases['phase'].items():
    D=np.load('cases/t3_phase'+tag+'.npz')
    for gap in sorted({0,setup['gap']}):
        try:
            a=sp.extract(sp.SParameters(D['f'],D['s11'],D['s21']),sp.SampleSetup(setup['d']*.0254,gap*.0254,gap*.0254))
            print(tag,gap,a.branch,np.max(abs(a.eps-D['e'])),np.max(abs(a.mu-D['m'])),a.notes)
        except Exception as e:print(tag,e)
for tag in cases['kk']:
    D=np.load('cases/t3_kk'+tag+'.npz')
    try:
        a=md.check_causality(D['f'],D['e'])
        print(tag,a.verdict,a.rms,a.bend)
    except Exception as e: print(tag,e)
for tag,(f,d,w,v,E,_) in cases['mix'].items():
    n=len(w)
    try:
        req=ds.MixSearchRequest(c.UncertaintyConfig(False,0,0,0),[dict(file=str(i),parts=1.,density=1.) for i in range(n)],[f],c.normalize_mix_rule('linear'),False,True,None,d,dict(angles=[0],wave_pol='te',metric_key='metal_loss_db',target=-50,direction='at_most',unit='dB'),'nominal',413412,[0]*n,[1]*n,200,5,True)
        res=ds.run_mix_search(req,read_table=lambda i:c.MaterialTable([1.,20.],[complex(v[int(str(i))])]*2,[1.]*2))
        print(tag,res[0][0],res[-1])
    except Exception as e: print(tag,e)
for tag,(lo,hi,ls,table) in cases['rows'].items():
    D=np.load('out/t3_dense'+tag+'.npz')
    try:
        a=ir.refine_stack_rows([lo,hi],L(ls,table))
        z=np.interp(D['f'],a.frequencies,a.impedance)
        error=abs((z-z0)/(z+z0)-D['r'])
        print(tag,len(a.impedance),a.after,a.unresolved,np.max(error),D['f'][np.argmax(error)],np.sum(error>.01))
    except Exception as e: print(tag,e)
