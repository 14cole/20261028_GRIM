"""Straight-line split, reordering, save, copy, move and rebuild checks."""
from fuzz import *
from ghost_backend.assembly.fields import _load_grim
from GRIM_Backend.assembly.vehicle_copy import copy_with_files,result_files
from GRIM_Backend.assembly.recipe import read_feature_assembly_recipe
from GRIM_Backend.assembly.headless import run_recipe
from GRIM_Backend.tests.test_assembly_features import write_line_response
import shutil
def test(n,reverse):
    with tempfile.TemporaryDirectory() as t:
        d=Path(t)/'source'
        d.mkdir()
        f=np.array([1.,3.])
        az=np.arange(-139.,219.,3.)
        base=write(d/'b.grim',f,az,np.ones((2,2,len(az)))*.002j)
        line=d/'line.grim'
        angles=np.arange(0.,181.,5.)
        row=np.ones((len(angles),2))
        write_line_response(line,angles,f,-row,2*row)
        path=d/'path.csv'
        path.write_text('x,y,z,nx,ny,nz\n'+''.join(f'{p},0,0,0,0,1\n' for p in np.linspace(-1,1,n+1)))
        mesh=d/'skin.stl'
        write_stl(mesh,np.array([[[-5.,-5.,0.],[5.,-5.,0.],[0.,5.,0.]]]))
        vehicle=Vehicle(base,mesh,shadow=False)
        vehicle.add_line(line,path,folder=('Body','aux'))
        for j in ([1,0] if reverse else [0,1]):
            part=d/str(j)
            part.mkdir()
            file=write(part/'fixed.grim',f,az,np.ones((2,2,len(az)))*(.001+j*.003j),True)
            vehicle.add_3d_part(file,name='fixed'+str(j),folder='Parts')
        result=vehicle.build(d/'v.grim')
        read=lambda p:_load_grim(str(p))['_amp']
        a=read(result.output_path)
        src=d/'v.assembly.json'
        run_recipe(src)
        delta=abs(a-read(result.output_path)).max()
        target=Path(t)/'bundle'
        recipe,missing=copy_with_files(read_feature_assembly_recipe(src).values,target,'copy',result=result_files(result.output_path))
        assert not missing
        d.rename(d.with_name('removed'))
        dst=target.rename(target.with_name('moved'))
        run_recipe(dst/Path(recipe).name)
        return a,delta,abs(a-read(dst/'v.grim')).max()
if __name__=='__main__':
    with open('splits.csv','w',newline='') as file:
        w=csv.writer(file)
        w.writerow(['segments','reorder','split_and_order_m','reopen_m','moved_copy_m'])
        for n in [1,2,3,7,11,50]:
            for rev in [False,True]:
                a,d,b=test(n,rev)
                if n==1 and not rev:ref=a
                w.writerow([n,rev,abs(a-ref).max(),d,b])
