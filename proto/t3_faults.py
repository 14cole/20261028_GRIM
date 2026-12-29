"""Make private file copies and run each as a sibling of the original."""
from t3_common import *
import importlib.util
def faulty(module,old,new):
    src=Path(module.__file__)
    text=src.read_text()
    assert text.count(old)==1, old
    dst=Path('out')/('t3_fault_'+src.name)
    dst.write_text(text.replace(old,new))
    name='ibc.'+dst.stem
    spec=importlib.util.spec_from_file_location(name,dst)
    copy=sys.modules[name]=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(copy)
    print('fault',dst)
    return copy
lo,hi,l,_=cases['rows']['slab']
D=np.load('out/t3_denseslab.npz')
rows=faulty(ir,'ROW_TOLERANCE = 0.01','ROW_TOLERANCE = 1.01')
for mod in [ir,rows]:
    a=mod.refine_stack_rows([lo,hi],L(l))
    z=np.interp(D['f'],a.frequencies,a.impedance)
    err=np.max(abs((z-z0)/(z+z0)-D['r']))
    print('slab',len(a.impedance),err)
    assert (err>.01)==(mod is rows)
bad=faulty(c,'C0 = 1.0 /','C0 = 1.01 /')
for mod in [c,bad]:
    ls=[mod.LoadedLayer(d*.0254,False,0,mod.ConstantMaterial(complex(e),m),None) for d,e,m in l]
    z=mod.compute_stack_impedance(lo,ls,'pec')
    err=abs((z-z0)/(z+z0)-D['r'][0])
    print('solver',err)
    assert (err>1e-6)==(mod is bad)
phase=faulty(sp,'return best, note','return best+1, note')
D=np.load('cases/t3_phaseclean.npz')
for mod in [sp,phase]:
    a=mod.extract(mod.SParameters(D['f'],D['s11'],D['s21']),mod.SampleSetup(.265*.0254))
    err=np.max(abs(a.eps-D['e']))
    print('branch',err)
    assert (err>1e-6)==(mod is phase)
kk=faulty(md,'return CausalityCheck(quantity, f, expected, mismatch, gain_rows, verdict,','return CausalityCheck(quantity, f, expected, mismatch, gain_rows, CONSISTENT,')
D=np.load('cases/t3_kkreversed.npz')
for mod in [md,kk]:
    a=mod.check_causality(D['f'],D['e'])
    print('kk',a.verdict)
    assert (a.verdict=='consistent')==(mod is kk)
