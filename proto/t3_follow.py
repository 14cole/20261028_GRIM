from t3_common import *
more=json.loads(Path('cases/t3_follow.json').read_text())
def reflection(z):return (z-c.ETA0)/(z+c.ETA0)
def db(r):return 20*np.log10(abs(r))
for k in ['below','cancel']:
    for tag,(f,l,r,rc) in more[k].items():
        try:
            z=c.compute_stack_impedance(f,L(l),'pec')
            gamma=reflection(z)
            m=c.compute_angle_metrics_many([f],0,L(l),'te')
            print(k,tag,gamma,complex(r),abs(gamma-complex(r)),abs(gamma-complex(rc)),db(gamma),db(complex(r)),m['metal_loss_db'])
        except Exception as exc:print(k,tag,exc)
for tag,(lo,hi,(f,l,r,rc)) in more['mirror'].items():
    a=ir.refine_stack_rows([lo,hi],L(l))
    z=np.interp(f,a.frequencies,a.impedance)
    exact=c.compute_stack_impedance(f,L(l),'pec')
    print(tag,len(a.frequencies),a.after,a.unresolved,abs(reflection(z)-complex(r)),db(reflection(z)),db(complex(r)),db(reflection(exact)),abs(reflection(z)-reflection(exact)))
for tag,branch in more['phase'].items():
    D=np.load('cases/t3_lorentz'+tag+'.npz')
    data=sp.SParameters(D['f'],D['t']*0,D['t'])
    setup=sp.SampleSetup(float(tag)*.0254)
    a=sp.extract(data,setup)
    b=sp.extract(data,sp.SampleSetup(float(tag)*.0254,branch=branch))
    print('Lorentz',tag,branch,a.branch,a.eps[0],D['e'][0],np.max(abs(a.eps-D['e'])),np.max(abs(b.eps-D['e'])),a.notes)
