"""32-chord, imperial, axial-only repeat of two centered conducting domes."""
from score import *
from ghost_backend.twod.preparation import prepare_geometry
def repeat(name):
    unit='inches';scale=.0254
    p=root/'axial'/(name+'_32_inches');p.mkdir(exist_ok=True,parents=True)
    source=geo(name,32,unit)
    (p/'input.geo').write_text(source)
    snap=build_geometry_snapshot(*parse_geometry(source))
    skin,radii,jobs=ft._runs(snap,unit,10,True,1.5)
    _,_,materials,scale=prepare_geometry(jobs[-1][3],None,unit,mode='bor')
    adm=ft.skin_admittances(skin,materials,10,scale,[0.])
    z=np.zeros((4,2,2,1),complex)
    for i,has,refined,body in jobs:
        if refined:continue
        file=p/f'{i}_{int(has)}.npz'
        if not file.exists():
            print(file.relative_to(root),flush=True)
            result=ds.solve_monostatic_rcs_bor(body,[10.],[0.],geometry_units=unit,workers=1)
            ds._require_touching_quadrature(result,'base')
            np.savez(file,z=ft._amplitudes(result))
        z[i,int(has)]=np.load(file)['z']
    d=z[:,1]-z[:,0]
    v=np.mean([ft.endless_skin(d[:,i],radii,2*np.pi*scale/wave,[0.],a)[0] for i,a in enumerate(adm)])
    initial=np.load(root/'runs'/(name+'_16_meters')/'published.npz')['z'][0,0]
    ref=wave*mirror([0.],*profiles[name])[0,0]
    print(name, '32 chords',v, '16 chords',initial, 'exact',ref,'errors',db(v/ref),db(initial/ref),'change',db(v/initial),'phase',np.angle(v/ref,deg=True),flush=True)
    np.savez(p/'estimate.npz',v=v,d=d,ref=ref,initial=initial)
if __name__=='__main__':
    for s in ('metal','resin'):repeat(s)
