"""lvl.py: levels through the real entry of the PO Solver"""
from bod import *
import struct
FOLD=tempfile.mkdtemp()
import atexit, shutil; atexit.register(lambda: shutil.rmtree(FOLD,ignore_errors=True))
CAD=np.array([[0,0,1.],[1,0,0],[0,1,0]]).T      # my z (nose) -> +y of the CAD frame, my x -> +x
CAD=np.array([[1.,0,0],[0,0,1.],[0,-1.,0]])     # x -> x, z -> y (nose), y -> -z: right-handed
def stl(path,T):
    T=np.asarray(T,np.float32); n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); n/=np.maximum(np.linalg.norm(n,axis=1),1e-30)[:,None]
    a=np.zeros(len(T),dtype=[('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]); a['n'],a['v']=n,T
    with open(path,'wb') as f: f.write(b'\0'*80+struct.pack('<I',len(T))+a.tobytes())
    return path
def fields(T,ghz,az,el=0.,round_=True,**k):
    """(looks, VV HH) complex; azimuth from the nose toward +x"""
    p=stl(FOLD+f'/b{np.random.randint(1<<30)}.stl',T@CAD.T/.0254); az=np.asarray(az,float); cad=np.mod(90.-az,360.); order=np.argsort(cad)
    made=estimate_body_from_mesh(p,units='inches',output_grim=p[:-4]+'.grim',frequencies_ghz=list(np.atleast_1d(ghz)),azimuths_deg=cad[order],elevations_deg=[el],round_body=round_,**k)
    F=np.load(made['output'])['rcs_complex'][:,0,:,:2]; out=np.empty_like(F); out[order]=F; return out if np.ndim(ghz) else out[:,0]
def exact(line,ghz,az,away=2e-4):
    line=np.asarray(line,float); line=line if line[0,1]>line[-1,1] else line[::-1]; a=np.radians(az); L=np.stack([np.sin(a),0*a,np.cos(a)],1)
    return rb.solved_fields(rb.RoundBody(np.array([0.,0,1]),np.zeros(3),line,np.zeros(len(line)-1,int),1.,0.,36),L,[ghz])[:,0,1::-1]
db=lambda f: 10*np.log10(np.maximum(4*np.pi*np.abs(f)**2,1e-30)) if False else 20*np.log10(np.maximum(np.abs(f),1e-15))
def row(v,w=6): return ' '.join(f'{x:{w}.1f}' for x in v)
def drow(v,w=6): return ' '.join(f'{x:+{w}.1f}' for x in v)
def tell(name,F,G,az,groups=((0,10),(10,40),(40,80),(80,100),(100,140),(140,180)),below=30):
    """levels of F less those of G by sector, and the looks within 3 dB"""
    a,b=db(F),db(G); out=[]
    for k,p in ((0,'VV'),(1,'HH')):
        s=[]
        for lo,hi in groups:
            q=(az>=lo)&(az<=hi)
            if q.any(): d=(a-b)[q,k]; s.append(f'{lo}-{hi}: {10*np.log10(np.mean(np.abs(F[q,k])**2)/np.mean(np.abs(G[q,k])**2)):+5.1f} max {d[np.abs(d).argmax()]:+5.1f}')
        few=b[:,k]>b[:,k].max()-below; out.append(f'{p} within 3 dB {np.mean(np.abs(a-b)[:,k]<=3):4.0%} (upper {below} dB {np.mean(np.abs(a-b)[few,k]<=3):4.0%}) | '+' | '.join(s))
    for o in out: print(f'   {name:34s} {o}',flush=True)
