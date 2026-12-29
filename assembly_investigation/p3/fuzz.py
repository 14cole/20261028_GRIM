"""Generate a tilted sheet with asymmetric responses. Read back every Vehicle build."""
from pathlib import Path
import sys,csv,tempfile,time
import numpy as np
from concurrent.futures import ProcessPoolExecutor
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root),str(root.parent),str(root/'p1')]
import blind
from fixed import Vehicle,write
from ghost_backend.assembly.fields import _load_grim
from ghost_backend.io.grim import _save_grim_npz
from GRIM_Backend.tests.test_assembly_features import write_stl,write_round_part,bolt
from GRIM_Backend.datasets.transforms import translate_phase_center
from GRIM_Backend.datasets.grid import RcsGrid

def pack(d,name,f,az,el,S,delta):
    import json
    from fixed import COMPONENT_PHASE_REFERENCE,COMPONENT_AMPLITUDE_CONVENTION,COMPONENT_COMPLEX_FIELD_DOMAIN
    v=dict(azimuths=az,frequencies=f,polarizations=np.array(['VV','HH','VH']),
           rcs_domain='power_phase',power_domain='linear_rcs',raw_complex_amplitude_preserved=True,
           units=json.dumps(dict(azimuth='deg',elevation='deg',frequency='GHz',rcs_log_unit='dBsm',rcs_linear_quantity='sigma_3d')),
           phase_reference=COMPONENT_PHASE_REFERENCE,amplitude_convention=COMPONENT_AMPLITUDE_CONVENTION,
           complex_field_domain=COMPONENT_COMPLEX_FIELD_DOMAIN,combine_role='coherent')
    if delta:v['assembly_response_role']='features_only_delta'
    # The independent calculation uses V up, the native convention V down.
    A=np.stack([S[...,0,0],S[...,1,1],-S[...,0,1]],-1)
    v.update(elevations=np.array(el),rcs_amp_real=A.real,rcs_amp_imag=A.imag,
             rcs_power=(4*np.pi*abs(A)**2).astype('f'),rcs_phase=np.angle(A).astype('f'))
    return Path(_save_grim_npz(v,str(d/(name+'2.grim'))))

def trial(seed,variant='',detail=False,trace=None):
    rng=np.random.default_rng(seed)
    sz=lambda shape:.015*(rng.normal(size=shape)+1j*rng.normal(size=shape))
    stand=seed%5==0
    mirror='y' if seed%3 else None
    f=np.array([.75,3.1] if seed%2 else [1.8])
    az=np.arange(7)*43.+int(rng.integers(-170,15))
    el=np.array([-17.,0.,23.])
    body=sz((len(az),len(el),len(f),2,2))
    body[...,1,0]=body[...,0,1]
    a=np.arange(0.,360.,30.)
    e=np.arange(0.,91.,15.)
    mat=sz((len(e),len(a),len(f),2,2))
    mat[...,1,0]=mat[...,0,1]
    mat[-1]=.01*np.eye(2)
    theta=rng.uniform(-np.pi,np.pi)
    n=np.array([np.cos(theta),0,np.sin(theta)])
    u=np.array([0.,1,0])
    w=np.cross(n,u)
    anchor=n*.015
    plate=np.array([anchor-u*.5-w*.25,anchor+u*.5-w*.25,anchor+w*.5])
    rows=[]
    for j in range(int(rng.integers(1,4))):
        r=rng.uniform(-np.pi,np.pi)
        p=anchor+u*rng.uniform(.01,.13)+w*rng.uniform(-.1,.1)
        rows.append((p,n,u*np.cos(r)+w*np.sin(r)))
    if variant in ('move','turn'):
        assert mirror is None
        ang=np.deg2rad(31. if variant=='turn' else 0.)
        c,h=np.cos(ang),np.sin(ang)
        M=np.array([[c,-h,0],[h,c,0],[0,0,1.]])
        offset=np.array([.02,-.021,.025]) if variant=='move' else np.zeros(3)
        plate=plate@M.T+offset
        rows=[(M@p+offset,M@n,M@r) for p,n,r in rows]
        az=az+np.degrees(ang)
        phase=np.array([[np.exp(4j*np.pi*f*1e9/299792458*(blind.view(a0,e0)[0]@offset)) for e0 in el] for a0 in az])
        body*=phase[:,:,:,None,None]
    if variant=='trim':
        az,el,f,body=az[::2],el[1:],f[:1],body[::2,1:,:1]
        mat=mat[:,:,:1]
    with tempfile.TemporaryDirectory() as temp:
        d=Path(temp)
        base=pack(d,'body',f,az,el,body,False)
        reads=[]
        if stand:
            angles=np.arange(0.,91.,5.)
            part=write_round_part(d/'bolt.grim',angles,[0.],bolt if len(f)==1 else lambda i:bolt,f)
            with np.load(part,allow_pickle=False) as raw: payload=dict(raw)
            payload["coherent_sample_qa_json"]='{"operation":"coherent-subtract"}'
            with part.open("wb") as stream: np.savez(stream,**payload)
            vals=np.array([np.diag(q) for q in zip(*bolt(angles)[::-1])])
            reads=[blind.standing(blind.grid(angles,[0.],vals[None]))]*len(f)
        else:
            part=pack(d,'part',f,a,e,mat.swapaxes(0,1),True)
            if seed%7==1:
                shift=np.array([.001,-.002,.003])
                moved=d/'moved.grim'
                translate_phase_center(RcsGrid.load(str(part)),x_m=shift[0],y_m=shift[1],z_m=shift[2]).save(str(moved))
                part=moved
                for j,angle in enumerate(a):
                    for i,elev in enumerate(e):
                        mat[i,j]*=np.exp(-4j*np.pi*f*1e9/299792458*(blind.view(angle,elev)[0]@shift))[:,None,None]
            reads=[blind.grid(a,e,mat[:,:,k]) for k in range(len(f))]
        scale=.0254 if variant=='inches' else 1.
        mesh=d/'sheet.stl'
        faces=[plate]
        if variant=='split':
            mid=(plate[0]+plate[1])/2
            faces=[np.array([plate[0],mid,plate[2]]),np.array([mid,plate[1],plate[2]])]
        write_stl(mesh,np.array(faces)/scale)
        path=d/'p.csv'
        with path.open('w') as stream:
            out=csv.writer(stream)
            out.writerow('x,y,z,nx,ny,nz,roll_x,roll_y,roll_z'.split(','))
            for p,h,r in (rows[::-1] if variant=='reverse' else rows):
                out.writerow([*(p/scale),*h,*r])
        car=Vehicle(base,mesh,units='inches' if scale!=1 else 'meters')
        car.values.shadow=False
        car.add_3d_part(part,path,mirror=mirror,stand_up=stand)
        out=car.build(d/'out.grim')
        A=_load_grim(str(out.output_path))['_amp']
        ref=np.empty_like(A)
        for i,j,k in np.ndindex(body.shape[:3]):
            m=blind.Sum(f[k]*1e9,az[i],el[j],body[i,j,k])
            m.points(rows,reads[k],mirror,sheet=True)
            ref[i,j,k]=m.s[0,0],m.s[1,1],-m.s[0,1]
        if detail:
            if variant in ('move','turn'):return A/phase[...,None]
            return A
        err=abs(A-ref)
        dx=20*np.log10(abs(A/ref))
        if trace is not None:
            for i,j,k,l in np.ndindex(dx.shape):
                down=20*np.log10(abs(ref[:,j,k,l]).max()/abs(ref[i,j,k,l]))
                trace.writerow([seed,az[i],el[j],f[k],['VV','HH','VH'][l],down,dx[i,j,k,l],err[i,j,k,l]])
        q=np.unravel_index(abs(dx).argmax(),dx.shape)
        i,j,k,l=q
        down=20*np.log10(abs(ref[:,j,k,l]).max()/abs(ref[q]))
        return [seed,stand,bool(mirror),not stand and seed%7==1,len(rows),err.size,err.max(),dx[q],az[i],el[j],f[k],['VV','HH','VH'][l],down]
def run(s):
    row=trial(s)
    if s<40:
        a=trial(s,detail=True)
        row.extend(abs(trial(s,v,True)-a).max() for v in ('inches','split','reverse'))
    else: row.extend(['']*3)
    return row
if __name__=='__main__':
    if len(sys.argv)>1:
        for i in range(int(sys.argv[1])):print(trial(i),flush=True)
    else:
        with ProcessPoolExecutor(3) as workers,open('trials.csv','w',newline='') as file:
            w=csv.writer(file)
            w.writerow('seed standing mirror moved copies fields max_abs_m worst_dB az el GHz pol down_dB inches_m split_m reverse_m'.split())
            for row in workers.map(run,range(2048),chunksize=4):
                w.writerow(row)
                if row[0]%50==0:
                    file.flush()
                    print(row[0],flush=True)
