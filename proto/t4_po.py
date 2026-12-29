"""PO independent aperture normalization for specular directions.
Use the public PO mesh field at broadside and the PO local field kernels
at every angle because the single-look mesh driver is monostatic.
"""
from t4_run import f,wave,cases,folder,writer,np,math,Path
from GRIM_Backend.po.calculation import coated_skin as skin
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody,MeshShape,_pol_unit_vectors
import importlib.util,sys

def po(fault=False):
    module=skin
    if fault:
        path=Path(skin.__file__)
        src=path.read_text()
        line='table.sample(frequency) for frequency'
        assert line in src
        dst=folder/'t4_copy/src/GRIM_Backend/po/calculation/coated_skin.py'
        dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_text(src.replace(line,'table.sample(frequency).conjugate() for frequency'))
        spec=importlib.util.spec_from_file_location('wrong',dst)
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    def load(m):return module.bounded(module.skin_impedance(folder/f't4_{m}.csv',[f]))
    z={m:load(m) for m in 'ME'}
    err=[]
    vf=np.array([[0.,0.,1.]])
    width=32
    stream,w=writer('po_fault' if fault else 'po')
    for r in cases:
        m,p,a=r['material'],r['pol'],int(r['angle'])
        t=math.radians(a)
        s,b=math.sin(t),math.cos(t)
        # Axes, azimuth 180 on incidence, 0 on reflection.
        ray=np.array([[s,0.,-b]])
        look=np.array([s,0.,b])
        iv,ih=_pol_unit_vectors(-ray)
        rv,rh=_pol_unit_vectors(look)
        carried=np.stack([iv,ih],axis=1)[:,None]
        receive=(rv[0],rh[0])
        idx=0 if p=='TM' else 1
        def kernel(imp):
            return module.current_field(carried,ray,vf,imp[None,:],look,receive)[0,0,idx,idx]
        amp=kernel(z[m])
        metal=kernel(np.array([0j]))
        assert abs(abs(metal)-b)<1e-12
        g=-amp/metal
        v,h=module.plane_of_incidence(vf,-ray[0],iv[0],ih[0])
        facet=module.facet_return(z[m],b,v,h)
        assert abs(g+facet[idx][0])<1e-12 and abs(facet[2][0])<1e-12
        err.append(abs(g-complex(r['gamma_ibc'])))
        expected=4*math.pi*(wave*width**2*b)**2
        w.writerow((m,a,p,g,4*math.pi*(wave*width**2*abs(metal))**2,expected,width,'local',amp,metal))
    stream.close()
    print('local PO max error',max(err),'of',len(err),'differing >1e-6',sum(x>1e-6 for x in err))
    assert (max(err)<1.e-6)!=fault
    return z

def plate(z,width,n):
    edge=np.linspace(-width/2,width/2,n+1)*wave
    points=np.array([[x,y,0.] for x in edge for y in edge])
    corners=np.array([[i,i+n+1,i+n+2,i+1] for i in range(len(points)-n-1) if i%(n+1)!=n])
    triangles=points[corners[:,[[0,1,2],[0,2,3]]].reshape((-1,3))]
    b=MeshBody(MeshShape(triangles),bounces=1)
    def get(imp):return b.fields([[0.,0.,1.]],[f],impedance=imp,workers=1)[0,0]
    metal=get(None)
    print('PEC',width,n,metal, 'expected modulus',wave*width**2)
    for m in 'ME':
        amp=get(z[m])
        g=-amp[:2]/metal[:2]
        print('normal',m,g,20*np.log10(abs(g)))
if __name__=='__main__':
    if 'fault' in sys.argv:po(True)
    else:
        z=po()
        for width,count in [(8,1),(16,1),(32,1),(32,4)]:plate(z,width,count)
