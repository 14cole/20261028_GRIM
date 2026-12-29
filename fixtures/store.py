"""Regenerate the straight-edged fixtures. No GRIM imports."""
from pathlib import Path
import sys,json
import numpy as np
base=Path(__file__).resolve().parent
def build():
    sys.path.insert(0,str(base.parent/'plane'))
    import jump
    sys.path.insert(0,str(base.parent/'weak'))
    import reference as ref
    if not hasattr(ref,'polygon'):
        import importlib
        del sys.modules['reference']
        ref=importlib.import_module('reference')
    angles=np.array([0,75,200])
    ref.LOOK=np.array([np.cos(np.radians(angles)),np.sin(np.radians(angles))])
    points=np.array([[0.,0],[.08,.02],[.08,-.02],[0.,0]])
    data={}
    for case in ['wedge','corner']:
        if case=='wedge':
            coarse,fine=[ref.polygon(points,q,l) for q,l in [(8,9),(11,12)]]
        else:
            coarse,fine=[np.array([jump.fem('VV',5,l),jump.fem('HH',5,l)]) for l in [4,5]]
        for pol,x,y in zip(['VV','HH'],coarse,fine):
            err=max(abs(20*np.log10(abs(x/y))))
            change=max(abs(x-y))/max(abs(y))
            print(case,pol,err,change,flush=True)
            if err>.1 or change>.01:continue
            data[case+pol]=[[float(z.real),float(z.imag)] for z in y]
    (base/'fields.json').write_text(json.dumps(data,indent=2)+'\n')
def load(case,pol):
    v=json.loads((base/'fields.json').read_text())[case+pol]
    return np.array([0,75,200]),np.array([complex(*z) for z in v])
def compare_magnitude(case,pol,angles,values):
    a,v=load(case,pol)
    np.testing.assert_array_equal(a,angles)
    assert np.shape(values)==v.shape and np.all(np.isfinite(values))
    assert max(abs(20*np.log10(abs(values/v))))<.25
if __name__=='__main__':
    if '--build' in sys.argv:build()
    for case in ['wedge','corner']:
        for pol in ['HH','VV']:
            a,v=load(case,pol)
            compare_magnitude(case,pol,a,abs(v))
            try:compare_magnitude(case,pol,a,1.04*v)
            except AssertionError:pass
            else:raise ValueError('gain error was not detected')
    print('Fixture controls passed')
