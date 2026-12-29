"""P1 local PO only. Supply stack reflection directly to a facet, keeping
the existing VV, HH, VH ordering and PEC-relative convention. Never use
one scalar for all circulation modes or encode this in a scalar CSV.
"""
from t4_run import c,math,cmath,csv,folder,np,f,cases

def planar_facet(layers,frequency_ghz,theta_deg,across_v,across_h):
    if any(layer.anisotropic for layer in layers):
        raise ValueError('Only isotropic media')
    def returned(pol):
        m=c.compute_angle_metrics(frequency_ghz,theta_deg,layers,pol)
        return -cmath.rect(10**(m['metal_loss_db']/20), math.radians(m['metal_phase_deg']))
    te=returned('te')
    tm=returned('tm')
    change=te-tm
    return tm+change*across_v**2,tm+change*across_h**2,change*across_v*across_h

if __name__=='__main__':
    from ibc.ghost_coating import assess_scalar_coating,coating_report_text
    def layer(r):
        return c.LoadedLayer(float(r['d_inches'])*.0254, False,0,c.ConstantMaterial(complex(r['eps']),complex(r['mu'])),None)
    report=assess_scalar_coating([f],[layer(cases[0])],include_details=True)
    print('GHOST coating details:\n',coating_report_text(report))
    print('internal row',next(x for x in report['angles'] if x['angle_deg']==60 and x['polarization']=='TE'))
    errors=[]
    for r in cases:
        v,h,vh=planar_facet([layer(r)],f,int(r['angle']),0.,1.)
        g=-h if r['pol']=='TE' else -v
        assert vh==0
        exact=complex(r['gamma'])
        bias=float(r['error_db'])
        after=20*math.log10(abs(g/exact))
        errors.append((abs(bias),abs(after),abs(g-exact)))
        if abs(bias)>3: print('over 3 dB before',r['material'],r['angle'],r['pol'],bias)
    print('max and counts >3 dB',np.max(errors,axis=0),np.sum(np.array(errors)>3,axis=0))
