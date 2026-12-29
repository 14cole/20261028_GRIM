"""Use the PEC limit on columns whose whole uniform coating has exactly z=0.
No change to input geometry, frequency group, subdivision, dispatch, or output format."""
from plates import *

def patch_uniform_zero(z):
    src=textwrap.dedent(inspect.getsource(m.MeshBody._some))
    def edit(old,new):
        nonlocal src
        assert src.count(old)==1,old
        src=src.replace(old,new)
    edit('impedance, tables = coated', '''impedance, tables = coated
            assert len(impedance)==2
            impedance = np.where(_zero[None,:], 0., impedance)
            metal_strength = strength''')
    edit('if coated is None:', '''if coated is None or _zero[column]:
                if coated is not None: strength = metal_strength''')
    ns=dict(vars(m),_zero=np.asarray(z)==0.)
    exec(src,ns)
    return patch.object(m.MeshBody,'_some',ns['_some'])

def case(d,w,name,p,units,a,e,b,z,f):
    c=material(d,f,z)
    def run(c):
        q=d/'local.grim'
        info=m.estimate_body_from_mesh(p,units=units,output_grim=q,frequencies_ghz=f,
            azimuths_deg=a,elevations_deg=e,bounces=b,coating=c)
        with np.load(q) as saved: return saved['rcs_complex']
    bare=run(None)
    now=run(c)
    raw=cs.skin_impedance(c,f)
    with patch_uniform_zero(raw):
        fix=run(c)
    idx=raw==0
    ref=np.where(idx[None,None,:,None],bare,now)
    r=db(ref);n=db(now);x=db(fix)
    print(name,'max nonzero change m',abs((fix-now)[:,:,~idx]).max(),'max PEC error m (old,new)',
        abs((now-ref)[:,:,idx]).max(),abs((fix-ref)[:,:,idx]).max(),flush=True)
    print('co-pol >3 before/after',np.sum(abs((n-r)[...,:2])>3),np.sum(abs((x-r)[...,:2])>3),
        'max dB',abs((n-r)[...,:2]).max(),abs((x-r)[...,:2]).max(),flush=True)
    print('VH >3 before/after',np.sum(abs((n-r)[...,2])>3),np.sum(abs((x-r)[...,2])>3),
        'max dB',abs((n-r)[...,2]).max(),abs((x-r)[...,2]).max(),flush=True)
    for i,j,h,k in np.ndindex(r.shape):
        t=i,j,h,k
        w.writerow([name,a[i],e[j],f[h],['VV','HH','VH'][k],raw[h].real,raw[h].imag,
            'PEC' if idx[h] else 'unchanged',r[t],r.max()-r[t],n[t],n.max()-n[t],n[t]-r[t],int(abs(n[t]-r[t])>3),
            x[t],x.max()-x[t],x[t]-r[t],int(abs(x[t]-r[t])>3),abs(now[t]-ref[t]),abs(fix[t]-ref[t])])

if __name__=='__main__':
    f=np.array([1.,3.,5.,7.,10.])
    z=np.array([0j,.4+.15j,0j,.75-.3j,0j])
    with tempfile.TemporaryDirectory() as folder,open('zero.csv','w') as out:
        d=Path(folder)
        w=csv.writer(out)
        w.writerow(('model az el GHz pol norm_Re norm_Im control ref_dBsm ref_depth_dB old_dBsm old_depth_dB '
            'old_error_dB old_gt3 new_dBsm new_depth_dB new_error_dB new_gt3 old_error_m new_error_m').split())
        case(d,w,'double-sided',plate(d,True),'meters',[0,27],[0,.001,.01,.1,1,5,15,30,90],1,z,f)
        case(d,w,'rocket',Path(m.__file__).parents[1]/'example'/'rocket.exo','inches',
            [0,12,45,60,89,90,222,310],[0,30,60],None,z,f)
