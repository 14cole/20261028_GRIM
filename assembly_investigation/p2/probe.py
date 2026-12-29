"""Measure the isolated point multiplier with a unit isotropic test file."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'p1'))
from fixed import *

def gate(az):
    with tempfile.TemporaryDirectory() as temp:
        d=Path(temp)
        f=np.array([1.])
        body=write(d/'body.grim',f,az,np.zeros((1,2,len(az))))
        p=write(d/'test.grim',f,np.arange(0,360,5),np.ones((1,2,72)),True)
        with np.load(p,allow_pickle=False) as z:
            data=dict(z)
        data['elevations']=np.arange(0,91,5)
        for k,v in data.items():
            if v.ndim==4:
                data[k]=np.repeat(v,19,axis=1)
        from ghost_backend.io.grim import _save_grim_npz
        from ghost_backend.assembly.fields import _load_grim
        _save_grim_npz(data,str(d/'delta.grim'))
        csv=d/'point.csv'
        csv.write_text('x,y,z,nx,ny,nz,roll_x,roll_y,roll_z\n3,0,0,1,0,0,0,1,0\n')
        mesh=d/"sheet.stl"
        mesh.write_text("solid side\nfacet normal 1 0 0\nouter loop\nvertex 3 -5 -5\nvertex 3 5 -5\nvertex 3 0 5\nendloop\nendfacet\nendsolid side\n")
        car=Vehicle(body,mesh)
        car.values.shadow=False
        car.add_3d_part(d/'delta.grim',csv)
        res=car.build(d/'out.grim')
        a=abs(_load_grim(str(res.output_path))['_amp'][:,0,0,:2])*SCALE
        assert np.max(abs(a[:,0]-a[:,1]))<1e-6
        return a[:,0]
if __name__=='__main__':
    az=np.r_[0.,60.,89.,90.,90.1,90.24,90.25,90.26,91.,120.,180.]
    print(az,gate(az))
