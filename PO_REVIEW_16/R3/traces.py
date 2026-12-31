"""Flux on exactly coincident roots and on displaced but corresponding edges."""
from comparisons import *

def norm(x):return tile(np.linalg.norm(x,axis=(0,1))).ravel()

def span(v,c):
    out=[]
    for h in HULLS:
        a,b=[v[c,g][h] for g in GRIDS]
        x,y=a['roots'],b['roots']
        np.testing.assert_array_equal(a['edges'],b['edges'])
        d=base()
        d['case']=c;d['method']=h
        d['root16']=norm(x)
        d['root24']=norm(y)
        d['relative']=norm(y-x)/d.root16
        d['over10']=d.relative>.1
        d['over20']=d.relative>.2
        # Complex projection of the finer vector onto the original vector.
        s=(x.conj()*y).sum((0,1))
        z=s/(abs(x)**2).sum((0,1))
        d['phase_deg']=np.angle(tile(z),deg=True).ravel()
        d['projected_scale']=abs(tile(z)).ravel()
        d['remainder']=norm(y-x*z)/d.root16
        np.testing.assert_allclose(d.relative**2,d.remainder**2+abs(tile(z)-1).ravel()**2,atol=2.e-14)
        d['level16_dBsm']=db(a['amp']).ravel()
        d['level24_dBsm']=db(b['amp']).ravel()
        d['signed_dB']=d.level24_dBsm-d.level16_dBsm
        d['depth_dB']=(db(a['amp']).max(0)-db(a['amp'])).ravel()
        d['depth_bin']=10*np.floor(d.depth_dB/10).astype(int)
        d['within_half']=abs(d.signed_dB)<=.5
        d['within_half_over10']=d.within_half&d.over10
        out.append(d)
    out[1]['fit_worse']=out[1].relative>out[0].relative
    return pd.concat(out,ignore_index=True)

def root_stats(v,by):
    return v.groupby(['case','method']+by,sort=False).agg(
        n=('relative','size'),median=('relative','median'),worst=('relative','max'),
        median_remainder=('remainder','median'),max_phase_deg=('phase_deg',lambda y:abs(y).max()),
        above10=('over10','sum'),above20=('over20','sum'),within_half=('within_half','sum'),
        within_half_above10=('within_half_over10','sum'),
        fit_worse=('fit_worse',lambda y:y.sum(min_count=1))).reset_index()

def motion(v,case,grid):
    """Track flux per unit length, with and without the incident phase shift."""
    x=v[case,grid]
    d=base();d['case']=case;d['grid']=grid
    direction=np.repeat(model.whole.looks(np.arange(0,90,5),np.array([-60.,0.,60.]))[0],2,axis=0)
    k=2*np.pi*10000/299.792458
    center=lambda h:x[h]['edges'].mean(axis=2)
    def density(h):
        p=x[h]['edges']
        length=np.linalg.norm(p[:,:,1]-p[:,:,0],axis=2)
        return x[h]['roots']/length[:,:,None]
    def shift(h):return np.exp(1j*k*((center(h)-center('half'))@direction.T))
    mid=density('half')
    ref=norm(mid)
    for h in ('taper','cylinder'):
        d[h+'_relative']=norm(density(h)-mid)/ref
        d[h+'_adjusted']=norm(density(h)/shift(h)-mid)/ref
    approx=(density('taper')+density('cylinder'))/2
    adjusted=(density('taper')/shift('taper')+density('cylinder')/shift('cylinder'))/2
    d['raw_interpolation']=norm(approx-mid)/ref
    d['adjusted_interpolation']=norm(adjusted-mid)/ref
    d['adjustment_helps']=d.adjusted_interpolation<d.raw_interpolation
    d['above10']=d.adjusted_interpolation>.1
    d['above50']=d.adjusted_interpolation>.5
    return d

def motion_stats(v):
    return v.groupby(['case','grid','region'],sort=False).agg(n=('above10','size'),
        taper=('taper_relative','median'),cylinder=('cylinder_relative','median'),
        taper_adjusted=('taper_adjusted','median'),cylinder_adjusted=('cylinder_adjusted','median'),
        plain=('raw_interpolation','median'),adjusted=('adjusted_interpolation','median'),
        helps=('adjustment_helps','sum'),above10=('above10','sum'),above50=('above50','sum')).reset_index()
