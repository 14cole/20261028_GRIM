"""Small rerun of T3 findings from committed inputs. No new reference run needed."""
from t3_common import *
more=json.loads(Path('cases/t3_follow.json').read_text())
extra=json.loads(Path('cases/t3_challenge.json').read_text())
def gamma(z):return (z-c.ETA0)/(z+c.ETA0)
def db(g):return 20*np.log10(abs(g))
def compare(label,record):
    f,l,r,rc=record
    g=gamma(c.compute_stack_impedance_many([f],L(l),'pec')[0])
    print(label,'solver / SI / same constants, dB:',db(g),db(complex(r)),db(complex(rc)),
          'same-constants |error|:',abs(g-complex(rc)), 'got',g,'vs',complex(rc))
for tag in ('5-1.0','5-0.0'):
    lo,hi,(f,l,r,rc)=more['mirror'][tag]
    a=ir.refine_stack_rows([lo,hi],L(l))
    g=gamma(np.interp(f,a.frequencies,a.impedance))
    g0=gamma(c.compute_stack_impedance(f,L(l),'pec'))
    print(tag,a.note(),f,db(g),'dB vs',db(g0),'dB, |ΔΓ|',abs(g-g0))
    compare(tag,(f,l,r,rc))
lo,hi,l,table=cases['rows']['kink']
print('kink',ir.refine_stack_rows([lo,hi],L(l,table)).note())
for tag in ('(6.999, 1000000.0)','(7.001, 1000000.0)'):
    try:compare(tag,more['below'][tag])
    except ValueError as err:print(tag,err)
compare('N12 retuned',extra['cancel']['12'])
compare('N9',more['cancel']['9'])
D=np.load('cases/t3_lorentz0.24.npz')
data=sp.SParameters(D['f'],D['t']*0,D['t'])
for b in (None,1):
    a=sp.extract(data,sp.SampleSetup(.24*.0254,branch=b))
    print('Lorentz',a.branch,a.eps[0],D['e'][0],a.notes)
