"""Track sphere phase through physical solves, Assembly and engineering cuts."""
from fuzz import *
from ghost_backend.bor.solver import solve_bor
from ghost_backend.assembly.fields import save_monostatic_grim,radar_grid_aspects
from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
from GRIM_Backend.plotting.engineering_tools import dataset_cut
from scipy.spatial import ConvexHull
from modal import sphere,solve_body
from fixed import SCALE,_load_grim
az=np.arange(-150.,201.,30.)
el=np.array([-21.,0.,32.])
f=2.
R=.0762
dy=.021
th=radar_grid_aspects(az,el,90.,0.)
def source(d,solver,level,y):
    path=d/'source.grim'
    if solver=='BoR':
        t=np.linspace(0,np.pi,level+1)
        line=np.c_[R*np.sin(t),R*np.cos(t)+y]
        line[[0,-1],0]=0.
        r=solve_bor(line,f*1e9,th)
        save_monostatic_grim({f:dict(theta_deg=th,amp_vv=r['amp_vv'],amp_hh=r['amp_hh'])},
                             line,str(path),azimuths_deg=az,elevations_deg=el,axis_az_deg=90.,axis_el_deg=0.)
    if solver=='PO':
        i=np.arange(level)+.5
        z=2*i/level-1
        a=np.pi*(np.sqrt(5.)-1)*i
        u=np.sqrt(1-z*z)
        v=R*np.c_[np.cos(a)*u,np.sin(a)*u,z]
        faces=v[ConvexHull(v).simplices]
        flip=np.einsum('ij,ij->i',faces[:,0],np.cross(faces[:,1],faces[:,2]))<0
        faces[flip]=faces[flip,::-1]
        mesh=d/'ball.stl'
        write_stl(mesh,faces+[0,y,0])
        estimate_body_from_mesh(mesh,units='meters',output_grim=path,frequencies_ghz=[f],azimuths_deg=az,elevations_deg=el,bounces=1)
    if solver=='independent':
        t,p,v=sphere(3.,level,.65)
        for grid in (t,p,v):grid[:,1]+=y/.0254
        F,_,_=solve_body((t,p,v),f,np.degrees(np.arcsin(np.sin(np.radians(az[:,None]))*np.cos(np.radians(el)))).ravel(),0.,16,12)
        path=pack(d,'own',[f],az,el,F.T.reshape(len(az),len(el),1,2,1)*np.eye(2)/SCALE,False)
    return path

def run(solver,level,y):
    with tempfile.TemporaryDirectory() as temp:
        d=Path(temp)
        p=source(d,solver,level,y)
        raw=_load_grim(str(p))['_amp'][:,:,0,:2]
        v=Vehicle(p)
        v.values.shadow=False
        out=v.build(d/'built.grim')
        g=RcsGrid.load(str(out.output_path))
        cut=np.stack([[dataset_cut(g,'azimuth',elevation_index=j,polarization=q).field
                      for q in ['VV','HH']] for j in range(len(el))],axis=1).transpose(2,1,0)
        print(solver,level,y,cut[0,0],raw[0,0]*SCALE,abs(cut-raw*SCALE).max(),flush=True)
        return cut
if __name__=='__main__':
    ph=np.exp(4j*np.pi*f*1e9*dy/299792458*np.sin(np.radians(az[:,None]))*np.cos(np.radians(el)))
    with open('phase.csv','w',newline='') as stream:
        out=csv.writer(stream)
        out.writerow('solver GHz pol az el ref_dBsm down_dB fine_minus_reference_dB phase_error_deg fine_minus_coarse_dB translation_error_deg'.split())
        for name,levels in [('independent',[30,36]),('BoR',[32,64]),('PO',[800,3200])]:
            rough=run(name,levels[0],dy)
            centered=run(name,levels[1],0.)
            fine=run(name,levels[1],dy)
            if name=='independent':ref=fine
            db=lambda x:20*np.log10(abs(x))
            deg=lambda x:np.angle(x,deg=True)
            trans=deg(fine/centered/ph[:,:,None])
            print(name,'trans',abs(trans).max(),'refine',abs(db(fine/rough)).max(),'db',abs(db(fine/ref)).max(),'phase',abs(deg(fine/ref)).max(),flush=True)
            for i,j,k in np.ndindex(fine.shape):
                a=(i,j,k)
                out.writerow([name,f,['VV','HH'][k],az[i],el[j],db(ref[a]),db(ref[:,j,k]).max()-db(ref[a]),db(fine[a]/ref[a]),deg(fine[a]/ref[a]),db(fine[a]/rough[a]),trans[a]])
