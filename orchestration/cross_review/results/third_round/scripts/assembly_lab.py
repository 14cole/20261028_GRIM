"""Own helpers: small meshes, synthetic responses, and an own direct sum along lines."""
import json, os, struct, sys, shutil, time
from pathlib import Path
import numpy as np
C0=299792458.0
W=Path.cwd()
if not (W/"ex").exists(): shutil.copytree(Path(sys.argv[1])/"GRIM_Backend"/"assembly"/"example",W/"ex")
TAG="old" if "v211" in sys.argv[1] else "new"

def fresh(name):
    d=W/"work"/(name+"_"+TAG)
    shutil.rmtree(d,ignore_errors=True); d.mkdir(parents=True)
    return d

def stl(path,tri):
    tri=np.asarray(tri,float)
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); n/=np.maximum(np.linalg.norm(n,axis=1),1e-300)[:,None]
    with open(path,"wb") as f:
        f.write(b"\0"*80); f.write(struct.pack("<I",len(tri)))
        for a,b in zip(n,tri):
            f.write(struct.pack("<12fH",*a,*b.ravel(),0))
    return path

def box(lo,hi,n=(1,1,1)):
    """Closed box, outward."""
    lo,hi=np.asarray(lo,float),np.asarray(hi,float); T=[]
    for ax in range(3):
        u,v=(ax+1)%3,(ax+2)%3
        us=np.linspace(lo[u],hi[u],n[u]+1); vs=np.linspace(lo[v],hi[v],n[v]+1)
        for side,at in ((1,hi[ax]),(-1,lo[ax])):
            for i in range(n[u]):
                for j in range(n[v]):
                    q=np.zeros((4,3)); q[:,ax]=at
                    q[:,u]=[us[i],us[i+1],us[i+1],us[i]]; q[:,v]=[vs[j],vs[j],vs[j+1],vs[j+1]]
                    if side<0: q=q[::-1]
                    T+= [q[[0,1,2]],q[[0,2,3]]]
    return np.array(T)

def revolve(xr,ntheta,axis=0):
    """Closed body of revolution about axis from an outline [(x,r)...], x growing."""
    xr=np.asarray(xr,float); th=np.linspace(0,2*np.pi,ntheta+1); T=[]
    def P(x,r,t):
        p=np.zeros(3); p[axis]=x; p[(axis+1)%3]=r*np.cos(t); p[(axis+2)%3]=r*np.sin(t); return p
    for (x0,r0),(x1,r1) in zip(xr[:-1],xr[1:]):
        for a,b in zip(th[:-1],th[1:]):
            p00,p01,p10,p11=P(x0,r0,a),P(x0,r0,b),P(x1,r1,a),P(x1,r1,b)
            if r0>0: T.append([p00,p11,p01] if r1>0 else [p00,p10,p01])
            if r1>0: T.append([p00,p10,p11])
    T=np.array(T)
    # outward check by volume
    v=np.einsum("ij,ij->i",T[:,0],np.cross(T[:,1],T[:,2])).sum()/6
    if v<0: T=T[:,::-1]
    return T

UNITS3=json.dumps({"azimuth":"deg","elevation":"deg","frequency":"GHz","rcs_log_unit":"dBsm","rcs_linear_quantity":"sigma_3d","angular_coordinate_system":"conic"})
UNITS2=json.dumps({"azimuth":"deg","elevation":"deg","frequency":"GHz","rcs_log_unit":"dBke","rcs_linear_quantity":"sigma_2d"})

def body(path,az,el,fr,value=1e-3,mod=None):
    az,el,fr=(np.asarray(x,float) for x in (az,el,fr))
    f=np.full((len(az),len(el),len(fr),3),value,complex); f[...,2]=0
    if mod is not None: f=mod(f)
    np.savez(path,azimuths=az,elevations=el,frequencies=fr,polarizations=np.array(["VV","HH","VH"]),
        polarization_alias_primary=np.array("VV"),polarization_aliases_json=np.array('["VV", "HH", "VH"]'),
        rcs_domain=np.array("complex_amplitude"),power_domain=np.array("linear_rcs"),source_path=np.array("made up"),history=np.array("made up"),
        units=np.array(UNITS3),phase_reference=np.array("origin=(0,0,0) vehicle frame, convention=exp(+jwt), radar earth-frame V/H monostatic amplitude"),
        amplitude_convention=np.array("F physical far-field amplitude; sigma_3d=4*pi*|F|^2"),grim_format_version=np.int16(2),
        storage_kind=np.array("complex"),storage_domain=np.array("physical"),rcs_complex=f,
        complex_field_domain=np.array("coherent_radar_frame_far_field_amplitude"),polarization_basis=np.array("earth V/H"),combine_role=np.array("coherent"),
        assembly_angular_coordinate_contract=np.array("ghost.radar-azimuth-elevation.coming-from.deg.v1"))
    p=str(path); 
    if os.path.exists(p+".npz"): os.replace(p+".npz",p)
    return Path(path)

def line2d(path,fr,tm,te,step=1.0,full=True):
    """2-D response B(phi,f): HH = TM, VV = TE as GHOST stores it."""
    phi=np.arange(0,360 if full else 180+step/2,step); fr=np.asarray(fr,float)
    f=np.zeros((len(phi),1,len(fr),2),complex)
    for i,g in enumerate(fr):
        f[:,0,i,0]=te(phi,g); f[:,0,i,1]=tm(phi,g)
    np.savez(path,azimuths=phi,elevations=np.array([0.]),frequencies=fr,polarizations=np.array(["VV","HH"]),
        rcs_domain=np.array("complex_amplitude"),power_domain=np.array("linear_rcs"),source_path=np.array("x"),history=np.array("made up difference"),
        units=np.array(UNITS2),storage_kind=np.array("complex"),storage_domain=np.array("physical"),rcs_complex=f,grim_format_version=np.int16(2),
        complex_field_domain=np.array("2d_layer_potential_bare_integral_amplitude_B"),
        phase_reference=np.array("origin=(0,0), convention=exp(+jwt); stored complex field is the 2D layer-potential bare-integral amplitude B. The coefficient in u_s~exp(-j(kr-pi/4))/sqrt(8*pi*k*r)*A is A=j*B."),
        amplitude_convention=np.array("A_physical_asymptotic = +j * B_stored"),amplitude_version=np.array("2"),combine_role=np.array("coherent"))
    p=str(path)
    if os.path.exists(p+".npz"): os.replace(p+".npz",p)
    return Path(path)

def csv(path,lines):
    with open(path,"w") as f:
        f.write("line,x,y,z\n")
        for name,pts in lines:
            for p in pts: f.write(name+","+",".join("%.9g"%v for v in p)+"\n")
    return Path(path)

def field(path):
    d=np.load(path,allow_pickle=False)
    return d["azimuths"],d["elevations"],d["frequencies"],[str(p) for p in d["polarizations"]],d["rcs_complex"]

def look(az,el):
    a,e=np.radians(az),np.radians(el)
    return np.array([np.cos(e)*np.cos(a),np.cos(e)*np.sin(a),np.sin(e)])

def pol(az,el):
    a,e=np.radians(az),np.radians(el)
    v=np.array([np.sin(e)*np.cos(a),np.sin(e)*np.sin(a),-np.cos(e)])      # down
    h=np.array([-np.sin(a),np.cos(a),0.])
    return v,h

def direct(points,normals,d,v,h,k,tm,te,visible=None,edge=0.25,samples_per_wave=60):
    """Own direct sum over a polyline: points (n,3), normals (n,3) at the points (linear between). tm/te: functions of phi in deg -> B."""
    F=np.zeros(2,complex); lam=2*np.pi/k
    for p,q,n0,n1 in zip(points[:-1],points[1:],normals[:-1],normals[1:]):
        L=np.linalg.norm(q-p)
        if L==0: continue
        m=max(4,int(np.ceil(L/lam*samples_per_wave))); s=(np.arange(m)+.5)/m
        r=p+np.outer(s,q-p); t=(q-p)/L; n=n0+np.outer(s,n1-n0); n/=np.linalg.norm(n,axis=1)[:,None]
        tt=t-np.outer(n@t,np.ones(3))*n; tt/=np.linalg.norm(tt,axis=1)[:,None]
        b=np.cross(tt,n); dn,db=n@d,b@d
        lit=dn>=-np.sin(np.radians(edge)) if edge>0 else dn>1e-9
        if visible is not None: lit&=visible(r,n)
        phi=np.degrees(np.arctan2(np.maximum(dn,0),db))
        e1=tt-np.outer(tt@d,np.ones(3))*d; e1/=np.maximum(np.linalg.norm(e1,axis=1),1e-12)[:,None]
        e2=np.cross(d,e1)
        A,B=-tm(phi),te(phi)
        ph=np.exp(2j*k*(r@d))*L/m*lit
        F[0]+=np.sum(ph*((e1@v)**2*A+(e2@v)**2*B)); F[1]+=np.sum(ph*((e1@h)**2*A+(e2@h)**2*B))
    return F*np.sqrt(4*k)/(4*np.pi)       # the file holds sqrt(sigma_2d), and |B|^2 = 4 k sigma_2d
def db(x): return 20*np.log10(np.maximum(np.abs(x),1e-300))+10*np.log10(4*np.pi)

def samples(polylines,lam,per_wave=40,least=2):
    """r, t (in skin), n, b, ds of midpoint samples along polylines [(points m, normals)]."""
    R,T,N,S=[],[],[],[]
    for P,NN in polylines:
        P,NN=np.asarray(P,float),np.asarray(NN,float)
        for p,q,n0,n1 in zip(P[:-1],P[1:],NN[:-1],NN[1:]):
            L=np.linalg.norm(q-p)
            if L==0: continue
            m=max(least,int(np.ceil(L/lam*per_wave))); s=(np.arange(m)+.5)/m
            n=n0+np.outer(s,n1-n0); n/=np.linalg.norm(n,axis=1)[:,None]
            t=(q-p)/L; tt=t-(n@t)[:,None]*n; tt/=np.linalg.norm(tt,axis=1)[:,None]
            R.append(p+np.outer(s,q-p)); T.append(tt); N.append(n); S.append(np.full(m,L/m))
    R,T,N,S=np.concatenate(R),np.concatenate(T),np.concatenate(N),np.concatenate(S)
    return R,T,N,np.cross(T,N),S

def total(sam,az,el,k,tm,te,visible=None,edge=0.25,slant=None):
    """Own field [VV, HH] of the samples at one look."""
    R,T,N,B,S=sam; d=look(az,el); v,h=pol(az,el)
    dn,db_=N@d,B@d
    lit=dn>=-np.sin(np.radians(edge)) if edge>0 else dn>1e-9
    if visible is not None: lit=lit&visible(R,N,d)
    R,T,N,B,S,dn,db_=(x[lit] for x in (R,T,N,B,S,dn,db_))
    if not len(R): return np.zeros(2,complex)
    phi=np.degrees(np.arctan2(np.maximum(dn,0),db_))
    e1=T-(T@d)[:,None]*d; e1/=np.maximum(np.linalg.norm(e1,axis=1),1e-12)[:,None]; e2=np.cross(d,e1)
    A,C=-tm(phi),te(phi); ph=np.exp(2j*k*(R@d))*S
    return np.array([np.sum(ph*((e1@v)**2*A+(e2@v)**2*C)),np.sum(ph*((e1@h)**2*A+(e2@h)**2*C))])*np.sqrt(4*k)/(4*np.pi)
