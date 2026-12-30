"""Whole-build driver. Run from here with one BLAS thread per process."""
from pathlib import Path
import sys,time,resource,csv
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'p3'))
from fuzz import Vehicle,pack
from GRIM_Backend.tests.test_assembly_features import write_line_response
from ghost_backend.assembly import fields
from ghost_backend.assembly.fields import _load_grim

def inputs(d,n,na,nf):
    d.mkdir(exist_ok=True)
    f=np.linspace(1.,4.,nf)
    az=np.arange(na)*360./na
    el=np.arange(1.,14.)
    # Open planar sheet, normal +z. Binary STL.
    g=np.linspace(-60,60,n+1)
    X,Y=np.meshgrid(g,g)
    P=np.stack([X,Y,0*X],-1)
    t=np.empty(2*n*n,dtype=[('normal','<f4',3),('points','<f4',(3,3)),('attribute','<u2')])
    t['normal']=[0,0,1];t['attribute']=0
    for j,vs in enumerate([(P[:-1,:-1],P[:-1,1:],P[1:,1:]),(P[:-1,:-1],P[1:,1:],P[1:,:-1])]):
        t['points'][j::2]=np.stack(vs,axis=-2).reshape(-1,3,3)
    with (d/'sheet.stl').open('wb') as stream:
        stream.write(bytes(80)+len(t).to_bytes(4,'little'))
        t.tofile(stream)
    a,e,b=np.ix_(np.radians(az),np.radians(el),f)
    A=np.empty((na,len(el),len(f),2,2),complex)
    A[:]=np.array([[1.,.03j],[.03j,.8]])*np.exp(1j*(a+e+b))[...,None,None]*.1
    pack(d,'body',f,az,el,A,False)
    del A
    a=np.arange(0,360.,10)
    e=np.arange(0,91.,5)
    x,y,z=np.ix_(np.radians(a),np.radians(e),f)
    B=np.empty((len(a),len(e),nf,2,2),complex)
    B[:]=np.eye(2)*(.0003*np.exp(1j*(np.cos(x)*np.cos(y)+z)))[...,None,None]
    B[...,0,1]=B[...,1,0]=.0001j*np.cos(y)*np.sin(2*x)
    pack(d,'fastener',f,a,e,B,True)
    angles=np.arange(181.)
    row=np.exp(1j*np.radians(angles[:,None]))*f[None,:]*.005
    write_line_response(d/'seam.grim',angles,f,-row,row*.6j)
    with (d/'points.csv').open('w') as out:
        out.write('x,y,z,nx,ny,nz,angle\n')
        for j in range(50):
            for i in range(100):out.write(f'{i-49.5},{j-24.5},0,0,0,1,0\n')
    with (d/'lines.csv').open('w') as out:
        out.write('line,x,y,z,nx,ny,nz\n')
        for j in range(200):
            for x0 in [-1.,1.]:out.write(f'l{j},{x0},{30.+j*.125},0,0,0,1\n')

def rss():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024

def benchmark(d,kind,shadow):
    dest=d/kind
    dest.mkdir(exist_ok=True)
    if kind=='fast':
        from fast import install
        install()
    stages=[]
    start=time.perf_counter()
    def tick(label):
        t=time.perf_counter()-start
        print(label,round(t,3),round(rss()),flush=True)
        stages.append([label,t,rss()])
    v=Vehicle(d/'body2.grim',d/'sheet.stl',shadow=shadow)
    v.add_3d_part(d/'fastener2.grim',d/'points.csv')
    tick('points')
    v.add_line(d/'seam.grim',d/'lines.csv')
    tick('lines')
    fn=fields.sum_features
    def measured(*args,**kw):
        tick('enter_'+str(args[3]))
        r=fn(*args,**kw)
        tick('exit_'+str(args[3]))
        return r
    fields.sum_features=measured
    out=v.build(dest/'vehicle.grim',acknowledge_warnings=True)
    tick('saved')
    with open(d.name+'_'+kind+'.csv','w',newline='') as out:
        w=csv.writer(out)
        w.writerow(['stage','elapsed_s','peak_MiB'])
        w.writerows(stages)
if __name__=='__main__':
    kind,tag=sys.argv[1:3]
    d=Path(tag).resolve()
    if kind=='make':inputs(d,*map(int,sys.argv[3:]))
    else:benchmark(d,kind,'off' not in sys.argv)
