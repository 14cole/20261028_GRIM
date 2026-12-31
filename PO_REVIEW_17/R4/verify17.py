"""Recheck the stored physical decomposition without rebuilding the operators."""
import numpy as np
import pandas as pd
from fields17 import P,H,R16,AZ,EL,ROT,TEST,TAGS,CONTROL,SPACES,SITES,ORDERS
from fields17 import signature,points,invariant,norm,error
import validate_rows

def ray_gap(t,x):
    """Count intersections with a horizontal ray and find triangle clearance."""
    a=t[:,0]
    b=t[:,1]-a
    c=t[:,2]-a
    n=np.cross(b,c)
    sq=lambda v:np.sum(v*v,axis=-1)
    dot=lambda v,w:np.sum(v*w,axis=-1)
    def coords(y):
        return np.stack([dot(np.cross(y,c),n),dot(np.cross(b,y),n)],axis=1)/sq(n)[:,None]
    def inside(u):
        return (u.min(axis=1)>0)&(u.sum(axis=1)<1)
    d=x-a
    q=dot(d,n)
    direction=np.array([.951237,.31087,0])
    h=n@direction
    travel=np.divide(-q,h,out=np.zeros_like(q),where=abs(h)>1.e-16)
    hit=inside(coords(d+travel[:,None]*direction))&(travel>0)
    nearest=(q*q/sq(n))[inside(coords(d))].min(initial=np.inf)
    for k in range(3):
        e=t[:,(k+1)%3]-t[:,k]
        u=x-t[:,k]
        w=(dot(u,e)/sq(e)).clip(0,1)
        nearest=min(nearest,sq(u-w[:,None]*e).min())
    return hit.sum(),np.sqrt(nearest)

def locations():
    # Outside the two open seams a ray intersects only the corresponding
    # round end. All other sites lie strictly between the seams.
    loc=points()
    t=np.load(R16/'R2/mesh.npz')['t']
    top,tail=validate_rows.contour()
    rows=[]
    for i,x in enumerate(loc):
        v=np.array([np.linalg.norm(x[:2]),x[2]])
        crossings,nearest=ray_gap(t,x)
        for arc in [top,tail]:
            p=arc[:-1]
            d=np.diff(arc,axis=0)
            w=(np.sum((v-p)*d,axis=1)/np.sum(d*d,axis=1)).clip(0,1)
            nearest=min(nearest,np.linalg.norm(v-p-w[:,None]*d,axis=1).min())
            if arc[0,1]>x[2]>arc[-1,1]:
                r=np.interp(x[2],arc[::-1,1],arc[::-1,0])
                assert r>v[0]
                crossings+=1
        assert crossings%2==1 and nearest>.002
        assert (i<31)==(v[0]<.1016)
        rows.append(dict(index=SITES[i],part='body' if i<31 else 'fin',x_m=x[0],y_m=x[1],
                         z_m=x[2],gap_mm=1000*nearest,intersections=crossings))
    return pd.DataFrame(rows)

def incident_audit(loc,k):
    # Keep a fixed illumination and rotate the probes and readout frames.
    cols=[]
    for az in np.radians(AZ):
        for el in np.radians(EL):
            h=np.array([-np.sin(az),np.cos(az),0])
            d=np.cos(el)*np.array([np.cos(az),np.sin(az),0])+np.array([0,0,np.sin(el)])
            v=np.cross(h,d)
            for pol in [v,h]:
                a=[]
                for n in range(4):
                    T=np.linalg.matrix_power(ROT,n)
                    phase=np.exp(1j*k*(loc@T@d))
                    a.append(phase[:,None]*(pol@T.T)[None,:])
                cols.append(np.mean(a,axis=0).ravel())
    return np.stack(cols,axis=1)

def read(tag):
    with np.load(P/(tag+'.npz')) as a,np.load(P.parent/'R6'/(tag+'.npz')) as b:
        z,f=dict(a),dict(b)
    with np.load(P.parent/'R3'/(CONTROL[tag]+'.npz')) as c:
        check=c['left_E'][:,:,144:]
        for sl,name in [(slice(0,93),'held'),(slice(93,111),'fin')]:
            r=np.sqrt(np.mean(abs(check[:,:,sl])**2,axis=(1,2)))
            np.testing.assert_allclose(r,c[name][[0,2]].reshape(2,108),rtol=1.e-9)
        C=check.mean(axis=1)
        ref=c['amp']
        np.testing.assert_array_equal(c['loc'][SITES],z['loc'])
        np.testing.assert_array_equal(c['rule'],[2,4,6])
        assert c['panels']==87840 and c['unknowns']==175584 and c['nfit']==48
        assert abs(c['MHz']-TAGS[tag]*1000)<1.e-9
    if tag=='center':
        old=np.load(H/'PO_REVIEW_15/R5/standard.npz')['amp']
        assert error(ref,old)<1.e-7
    z.update(ref=ref,controls=C)
    return z,f

def audit(tag,z,f):
    close=np.testing.assert_allclose
    equal=np.testing.assert_array_equal
    assert z['GHz']==f['GHz']==TAGS[tag] and z['tag']==f['what']==tag
    assert abs(z['k']-2*np.pi*TAGS[tag]/.299792458)<1.e-10
    equal(z['sites'],SITES)
    equal(z['loc'],points())
    equal(z['orders'],ORDERS)
    equal(z['names'],SPACES)
    equal(z['az'],AZ)
    equal(z['el'],EL)
    equal(f['az'],np.arange(0,360,5))
    equal(f['el'],EL)
    equal(z['root_xyz'],f['root_xyz'])
    equal(z['root_xyz'],np.load(R16/'R1/currents.npz')['root_xyz'])
    close(z['signature'],signature(),atol=1.e-12)
    assert f['N']==19752 and f['ed'].shape==(13104,3)
    for key,x in z.items():
        if np.issubdtype(x.dtype,np.number):assert np.isfinite(x).all(),key
    val={k:float(z[k]) for k in ('map_gap','band_gap','drive_gap','seam_gap','response_gap')}
    val.update(GHz=TAGS[tag],end_direct=z['adjoint'].max(),incident=error(
               z['incident'],incident_audit(z['loc'],z['k'])))
    assert z['adjoint'].shape==(21,) and val['end_direct']<1.e-8 and val['incident']<1.e-11
    assert max(val[k] for k in val if k.endswith('_gap'))<1.e-4
    R=lambda a:z['sign']*a[z['edge']]
    close(abs(z['sign']),.5,atol=1.e-14)
    assert len(set(z['edge']))==42
    signature_row=z['signature'].conj()
    close(z['Rp'],R(z['p']))
    close(signature_row@z['Rp'],1.,atol=1.e-9)
    close(z['drive'],z['beta']*z['T8_q'],rtol=1.e-5,atol=1.e-9)
    dual=z['dual_checks']
    assert max(dual[:2])<1.e-7 and max(dual[2:])<1.e-5,dual
    val.update(forward=dual[0],transpose=dual[1],dual_current=dual[2],unit_root=dual[3],
               dual_wave=dual[4],dual_probe=error(*z['Hp']))
    for k in SPACES:
        X=z[k+'_root']
        close(X,f[k+'_root0'],atol=1.e-11)
        close(X,invariant(f['root_xyz'],f[k+'_root']),atol=1.e-10)
        close(z[k+'_q'],signature_row@X,atol=1.e-11)
        close(z[k+'_a0'],f[k+'_component'][0],atol=1.e-11)
        close(z[k+'_E'][1],z['incident']-z[k+'_band']-z[k+'_ends'],atol=1.e-10)
        close(f[k+'_amp'],np.tile(f['fixed']+f[k+'_component'].sum(axis=0).reshape(18,3,2),(4,1,1)))
        if k+'_sv' in z:
            close(z[k+'_Rv'],R(z[k+'_sv']),atol=1.e-12)
            close(z[k+'_Rv'],f[k+'_sv_vector'],atol=1.e-11)
            close(-z[k+'_drive']*f[k+'_sv_coeff']/(4*np.pi),f[k+'_sv_field'],atol=1.e-10)
            val[k+'_weak']=error(*z[k+'_Hv'])
        val[k+'_interior']=error(*z[k+'_E'])
        val[k+'_abs']=abs(np.diff(z[k+'_E'],axis=0)).max()
        assert val[k+'_interior']<1.e-6
    return val

def timing(tag,z,f):
    a,b=z['runtime'][:2]-z['dual_cost'][:2]
    return dict(GHz=TAGS[tag],probe_cpu=z['cost'][0],probe_wall=z['cost'][1],
                shell_CPU_s=float(f['cpu_s']),shell_peak_MiB=float(f['peak_MiB']),
                shell_wall_s=float(f['wall_s']),current_CPU_s=f['projection_cost'][0],
                current_wall_s=f['projection_cost'][1],current_peak_MiB=f['projection_cost'][2],
                fields_cpu=a,fields_wall=b,dual_cpu=z['dual_cost'][0],dual_wall=z['dual_cost'][1],
                post_peak_MiB=z['runtime'][2])
