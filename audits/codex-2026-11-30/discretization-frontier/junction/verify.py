"""Count characteristic roots inside two complex strips and compare actual exported fields."""
import json
from pathlib import Path
import numpy as np
from junction import residual
root=Path(__file__).parent
s=json.loads((root/'result.json').read_text())
def count(sectors,wall,pol,left,right,n):
    t=np.linspace(-1,1,n)
    h=.55
    hz=left+(right-left)*(1+t)/2
    # Dense vertical grid near the real axis to resolve the excluded zero mode.
    vert=1j*h*t**3
    z=np.r_[hz-1j*h,(right+vert)[1:],(hz[::-1]+1j*h)[1:],(left+vert[::-1])[1:]]
    vals=np.array([residual(v,sectors,wall,pol) for v in z])
    d=np.angle(vals[1:]/vals[:-1])
    assert np.max(np.abs(d))<1.0
    return round(np.sum(d)/(2*np.pi))
data=[]
for row in s['rows']:
    for ip,pol in enumerate(['TE','TM']):
        sectors=[(np.deg2rad(p['deg']),1/complex(*s['materials'][str(p['medium'])][ip])) for p in row['field_sectors']]
        nu,im=row['pol'][pol]['exponent']
        # Positive-real material angles imply |arg ν²| <= max(arg β)-min(arg β)
        # from the angular energy identity. Height .55 exceeds the resulting band.
        args=[np.angle(b) for _,b in sectors]; ymax=float(np.tan(.5*(max(args)-min(args))))
        assert ymax<.55
        pairs=[]
        for n in (221,441):
            pairs.append([count(sectors,row['walled'],pol,.001,nu-.01,n),count(sectors,row['walled'],pol,nu-.01,nu+.01,n)])
        assert pairs==[[0,1],[0,1]],pairs
        data.append(dict(coordinates=row['coordinates_inch'],pol=pol,counts_below_and_around=pairs,imag_energy_bound_at_real_1=ymax))
d={'root_counts':data}
if (root/'stock.grim').exists() and (root/'triple.grim').exists():
    with np.load(root/'stock.grim') as a, np.load(root/'triple.grim') as b:
        for name in ('frequencies','azimuths','polarizations','elevations'): np.testing.assert_array_equal(a[name],b[name])
        x,y=a['rcs_complex'][:,0,0,:],b['rcs_complex'][:,0,0,:]
        assert x.shape==y.shape==(180,2)
        d['P1_1GHz_peak_relative_field_change']=dict(zip(['TE','TM'],(np.max(np.abs(x-y),axis=0)/np.max(np.abs(x),axis=0)).tolist()))
(root/'checks.json').write_text(json.dumps(d,indent=2)+'\n')
print(d.get('P1_1GHz_peak_relative_field_change'),len(data),'angular checks')
