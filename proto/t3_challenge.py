from t3_common import *
cases=json.loads(Path('cases/t3_challenge.json').read_text())
db=lambda g:20*np.log10(abs(g))
for tag,(f,l,r,rc) in cases['cancel'].items():
    z=c.compute_stack_impedance(f,L(l),'pec')
    g=(z-c.ETA0)/(z+c.ETA0)
    print('retuned',tag,db(g),db(complex(r)),db(complex(rc)),abs(g-complex(rc)),c.compute_metal_loss_db_many([f],0,L(l),'te'))
for tag,(f,e,_) in cases['kk'].items():
    a=md.check_causality(np.array(f),np.array(e,dtype=complex))
    print(tag,a.verdict,a.rms,a.bend,a.text())
for tag,(f,d,w,v,E,_) in cases['mix'].items():
    n=len(w)
    try:
        req=ds.MixSearchRequest(c.UncertaintyConfig(False,0,0,0),[dict(file=str(i),parts=1.,density=1.) for i in range(n)],[f],c.normalize_mix_rule('linear'),False,True,None,d,dict(angles=[0],wave_pol='te',metric_key='metal_loss_db',target=-50,direction='at_most',unit='dB'),'nominal',413412,[0]*n,[1]*n,200,5,True)
        res=ds.run_mix_search(req,read_table=lambda i:c.MaterialTable([1.,20.],[complex(v[int(str(i))])]*2,[1.]*2))
        print(tag,res[0][0],res[-1])
    except Exception as e: print(tag,e)
