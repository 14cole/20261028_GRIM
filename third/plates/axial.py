"""Axial plate diagnostic. No mesh certificate issued here."""
from launch import *
from ghost_backend.twod.preparation import prepare_geometry
sys.path.insert(0,str(root.parent/'reference'))
from plug import plug
plugs['null']=(.12,.02,3-.03j,0.)
plugs['quarter']=(.12,.02,3-.03j,.00075)
def run(name,unit="meters",fine=False,largest_only=False):
    r,h,e,de=plugs[name]
    source=geo(name,16,unit)
    p=root/'axial'/(name+'_'+unit+('_fine' if fine else ''));p.mkdir(exist_ok=True,parents=True)
    (p/'input.geo').write_text(source)
    snap=build_geometry_snapshot(*parse_geometry(source))
    skin,radii,jobs=ft._runs(snap,unit,10,True,1.5)
    _,_,mat,scale=prepare_geometry(jobs[-1][3],None,unit,mode='bor')
    adm=ft.skin_admittances(skin,mat,10,scale,[0.])
    z=np.zeros((4,2,2,1),complex)
    for i,has,refined,body in jobs:
        if refined:continue
        if largest_only and i!=3:return
        out=p/f'{i}_{int(has)}.npz'
        if not out.exists():
            print(out,flush=True)
            result=ds.solve_monostatic_rcs_bor(ft._finer(body,1.5) if fine else body,[10.],[0.],geometry_units=unit,workers=1)
            ds._require_touching_quadrature(result,"fine" if fine else "base")
            np.savez(out,z=ft._amplitudes(result))
        z[i,int(has)]=np.load(out)['z']
    d=z[:,1]-z[:,0]
    vals=np.array([ft.endless_skin(d[:,i],radii,2*np.pi*scale/wave,[0.],a)[0] for i,a in enumerate(adm)])
    ref=wave*plug([0.],r,h,e,deps=de)[0,0]
    np.savez(p/'estimate.npz',vals=vals,d=d,r=radii,adm=adm,ref=ref)
    print(name,'reference',ref,'fit',vals.mean(),'ratio',vals.mean()/ref if ref else None,flush=True)
if __name__=='__main__':
    for profile in sys.argv[1:]:run(profile)
