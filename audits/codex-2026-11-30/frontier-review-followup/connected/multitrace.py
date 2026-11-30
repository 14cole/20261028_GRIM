"""Literal straight-panel multi-region physical traces for 2D Helmholtz TE/TM."""
import argparse, json, resource, time
from pathlib import Path
import numpy as np
from numpy.polynomial.legendre import leggauss, legvander
from scipy import linalg, special

C0 = 299792458.
def parse(path):
    lines = []
    media={0: (1+0j,1+0j)}
    mode=None; meta=None
    for x in Path(path).read_text().splitlines():
        x=x.split('#')[0].strip()
        if not x:continue
        if x.lower().startswith('dielectrics:'):mode='media';continue
        if x.lower().startswith('ibcs_resistances:'):mode='inactive';continue
        if x.lower().startswith('title:'):continue
        if x.lower().startswith('segment:'):mode='edges';continue
        if x.lower().startswith('properties:'):
            typ, _, ibc, pos, neg=map(int,x.split()[1:])
            if typ not in (2,3,4,5) or ibc:raise ValueError('unsupported boundary')
            meta={2:(0,-1),3:(0,pos),4:(pos,-1),5:(pos,neg)}[typ]
        elif mode=='edges':
            a,b=np.asarray(x.split(),float).reshape(2,2)
            lines.append((a,b,*meta))
        elif mode=='media':
            n,er,ei,mr,mi=map(float,x.split())
            media[int(n)]=(complex(er,ei),complex(mr,mi))
    if not lines:raise ValueError('no edges')
    return lines,media

def panels(edges, media,k,level,hfrac,project,gap_factor):
    wave=2*np.pi/(k*max(abs(np.sqrt(e*m)) for e,m in media.values()))
    ans=[]; nproj=0; gap_hit=set()
    for i,(a,b,left,right) in enumerate(edges):
        vec=b-a; length=np.linalg.norm(vec); cut=[0.,1.]
        h=hfrac*wave
        for j,(c,d,lc,rc) in enumerate(edges):
            if i==j or len({left,right}.intersection((lc,rc)) - {-1})==0:continue
            vj=d-c; projected=[v@vec/length**2 for v in (c-a,d-a)]; dist=[abs(vec[0]*v[1]-vec[1]*v[0])/length for v in (c-a,d-a)]
            # Only distinct edges; incident nodes already have physical corner grading.
            if project:
                for f,sg in zip(projected,dist):
                    if 1e-9<f<1-1e-9 and 1e-12<sg<.04*wave:
                        cut.append(f);nproj+=1
            if gap_factor and min(dist)>1e-12 and max(dist)<.04*wave and max(projected)>0 and min(projected)<1 and abs(np.dot(vec,vj))/(length*np.linalg.norm(vj))>.995:
                h=min(h,gap_factor*max(dist));gap_hit.add(i)
        cut=sorted(set(round(x,13) for x in cut))
        for s,t in zip(cut,cut[1:]):
            n=max(1,int(np.ceil((t-s)*length/h)))
            tt=np.linspace(0.,1.,n+1).tolist()
            # For n=1 do not repeat the midpoint.
            for d in range(1,level+1):
                z=2**(-d)/n;tt.extend((z,1-z))
            tt=sorted(set(tt))
            nodes=[a+vec*(s+(t-s)*z) for z in tt]
            ans.extend((x,y,left,right) for x,y in zip(nodes,nodes[1:]))
    return ans, nproj,len(gap_hit)

def finite_part(nodes, inv):
    # Hadamard finite part of integral l_j(t)/(t-s)^2, 0<t<1, for each test s.
    from numpy.polynomial.legendre import legder
    q=len(nodes)
    sample,wt=leggauss(q+1);sample=(sample+1)/2;wt=wt/2
    basis=legvander(2*sample-1,q-1)@inv
    deriv=2*legvander(2*nodes-1,q-2)@legder(inv,axis=0)
    eye=np.eye(q)
    delta=sample[None,:]-nodes[:,None]
    remainder=(basis[None,:,:]-eye[:,None,:]-delta[:,:,None]*deriv[:,None,:])/delta[:,:,None]**2
    return np.einsum('a,iaj->ij',wt,remainder)+np.log((1-nodes)/nodes)[:,None]*deriv-(1/nodes+1/(1-nodes))[:,None]*eye

def assemble(panels,media,k,q,near,robin=False,direct=False):
    g,w=leggauss(q);g=(1+g)/2;w=w/2
    u,wu=leggauss(near);u=(1+u)/2;wu=wu/2
    inv=linalg.inv(legvander(2*g-1,q-1))
    static_self=finite_part(g,inv) if robin else None
    starts=np.array([e[0] for e in panels]);ends=np.array([e[1] for e in panels])
    sides=np.array([e[2:] for e in panels],int)
    ds=ends-starts; lengths=np.linalg.norm(ds,axis=1);tang=ds/lengths[:,None]
    pn=np.stack([-tang[:,1],tang[:,0]],axis=1)
    x=(starts[:,None,:]+ds[:,None,:]*g[None,:,None]).reshape(-1,2)
    norm=np.repeat(pn,q,axis=0);reg=np.repeat(sides,q,axis=0);n=len(x)
    mats=np.zeros((6,n,n),complex)   # u->value, u->deriv, flux->value TE/TM, flux->deriv TE/TM
    both=reg[:,1]>=0
    for j,(a,b,left,right) in enumerate(panels):
        vec=b-a;h=lengths[j];nj=pn[j];tj=tang[j];xt=x-a
        along=xt@tj/h;signed=xt@nj
        my=np.arange(j*q,(j+1)*q);along[my]=g;signed[my]=0.
        ctr=along.clip(0,1)
        close=np.hypot((along-ctr)*h,signed)<h*.95
        touch=np.any(reg==left,axis=1) | (np.any(reg==right,axis=1) if right>=0 else False)
        for ii,nearby in [(np.flatnonzero(close&touch),True),(np.flatnonzero(~close&touch),False)]:
            if not len(ii):continue
            cx=ctr[ii,None]
            if nearby:
                offs=np.concatenate((-cx*u**4,(1.-cx)*u**4),axis=1)
                v=cx+offs;weights=h*np.concatenate([cx*4*u**3*wu,(1-cx)*4*u**3*wu],axis=1)
                s=(along[ii,None]-cx-offs)*h
                basis=(legvander(2*v-1,q-1)@inv)
            else:
                weights=(w*h)[None,:];s=(along[ii,None]-g)*h
            sig=signed[ii,None];r=np.hypot(s,sig)
            if nearby:r[weights==0]=1.
            nn=(norm[ii]@nj)[:,None];ux=(s*(norm[ii]@tj)[:,None]+sig*nn)/r;uy=sig/r
            proj=2*ux*uy-nn
            values=np.zeros((6,*r.shape),complex)
            sigsum=np.zeros(len(ii),float)
            direct_d=np.zeros(r.shape,complex) if direct else None
            direct_s=np.zeros((2,*r.shape),complex) if direct else None
            for mat,ori in [(left,-1),(right,+1)]:
                if mat<0:continue
                mask=(reg[ii,0]==mat)|(reg[ii,1]==mat)
                if not mask.any():continue
                sigsum[mask]+=ori
                rho=r[mask];eps,mu=media[mat];kk=k*np.sqrt(eps*mu)
                G=-.25j*special.hankel2(0,kk*rho)
                B=.25j*kk*special.hankel2(1,kk*rho)/rho
                Breg=B+1/(2*np.pi*rho**2)
                small=np.abs(kk)*rho<.012
                if small.any():
                    rr=rho[small];log=np.log(kk*rr/2)+np.euler_gamma
                    Breg[small]=kk**2*((log-.5)/(4*np.pi)+.125j)+kk**4*rr**2*((2.5-2*log)/(64*np.pi)-1j/64)
                # Use Breg for the difference of D, static part is added once after cancellation.
                values[0,mask]+=ori*(-Breg*rho*uy[mask])
                values[1,mask]+=ori*(kk**2*G*ux[mask]*uy[mask]+Breg*proj[mask])/k
                if direct:
                    weight=np.where(reg[ii[mask],0]==mat,1.,-1.)[:,None]*ori
                    direct_d[mask]+=weight*(-B*rho*uy[mask])
                    for ip,beta in enumerate((eps,mu)):
                        direct_s[ip,mask]-=weight*k*beta*G
                for ip,beta in enumerate((eps,mu)):
                    values[2+ip,mask]-=ori*k*beta*G
                    values[4+ip,mask]-=ori*beta*B*rho*ux[mask]
            B0=-1/(2*np.pi*r**2)
            values[0]-=sigsum[:,None]*B0*r*uy
            singular=sigsum[:,None]*B0*proj/k
            own=(ii//q)==j
            singular[own]=0 # actual self static finite part is supplied analytically
            values[1]+=singular
            if not robin:
                values[1,~both[ii]]=0.
                values[4:,~both[ii]]=0.
            if direct:
                values[1,both[ii]]=direct_d[both[ii]]
                values[4:,both[ii]]=direct_s[:,both[ii]]
            block=(np.einsum('vpw,pw,pwa->vpa',values,weights,basis,optimize=False)
                   if nearby else values*weights)
            if robin and np.any(own):
                block[1,own,:]+=sigsum[own,None]*static_self[ii[own]%q]/(2*np.pi*h*k)
            mats[:,ii,j*q:(j+1)*q]=block
    return mats,x,norm,reg,(lengths[:,None]*w).ravel()

def solve(mat,x,norm,reg,w,media,k,robin=False,direct=False):
    angles=np.arange(0.,360.,2.);d=np.array([np.cos(np.deg2rad(angles)),np.sin(np.deg2rad(angles))])
    inc=np.exp(1j*k*x@d);cos=norm@d;n=len(x);i=np.arange(n)
    trans=reg[:,1]>=0;air=reg[:,0]==0
    assert not np.any(reg[:,1]==0), 'this implementation expects air on the left'
    mat[0,i,i]+=np.where(trans,1.,.5)
    out={'angles':angles};diagnostics={}
    for ip,pol in enumerate(('TE','TM')):
        uvalid=trans|bool(ip==0);qvalid=trans|bool(ip==1)
        beta=np.array([sum(media[r][ip] for r in pair if r>=0)/2 for pair in reg])
        Nq=mat[4+ip].copy();Nq[i,i]+=np.where(trans,0.,beta) if direct else beta
        upper_u=mat[0][:,uvalid].copy();upper_q=mat[2+ip][:,qvalid].copy()
        boundary_rhs=inc*air[:,None];normal_rhs=1j*cos*inc*air[:,None]
        if robin:
            # The active region lies left of the right-hand PEC. Its outward
            # normal is opposite the canonical left normal; divide out beta.
            multiplier=-1j/(2*beta[~trans,None])
            upper_u[~trans]+=multiplier*mat[1][np.ix_(~trans,uvalid)]
            upper_q[~trans]+=multiplier*Nq[np.ix_(~trans,qvalid)]
            boundary_rhs[~trans]+=multiplier*normal_rhs[~trans]
        A=np.block([[upper_u,upper_q], [mat[1][np.ix_(trans,uvalid)],Nq[np.ix_(trans,qvalid)]]])
        rhs=np.vstack([boundary_rhs,boundary_rhs[trans] if direct else normal_rhs[trans]])
        f=linalg.lu_factor(A);xx=linalg.lu_solve(f,rhs);cond=1/linalg.lapack.zgecon(f[0],np.linalg.norm(A,1))[0]
        u=np.zeros_like(inc);flux=u.copy()
        u[uvalid]=xx[:sum(uvalid)];flux[qvalid]=xx[sum(uvalid):]
        out[pol]=np.sum((w[air,None]*inc[air])*k*(flux[air]-1j*cos[air]*u[air]),axis=0)
        diagnostics[pol]=dict(cond1=float(cond),unknowns=len(A),residual=float(np.max(np.abs(A@xx-rhs))))
    return out,diagnostics

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('geometry',type=Path);p.add_argument('frequency',type=float)
    p.add_argument('order',type=int);p.add_argument('depth',type=int);p.add_argument('out',type=Path)
    p.add_argument('--no-projection',action='store_true');p.add_argument('--gap-factor',type=float,default=0)
    p.add_argument('--length-lambda',type=float,default=.4);p.add_argument('--near',type=int,default=32);p.add_argument('--pec-robin',action='store_true');p.add_argument('--direct',action='store_true')
    a=p.parse_args();t=time.perf_counter();edges,media=parse(a.geometry);k=2*np.pi*a.frequency*1e9/C0
    pp,nproj,gap_hits=panels(edges,media,k,a.depth,a.length_lambda,not a.no_projection,a.gap_factor)
    mat,x,normal,reg,w=assemble(pp,media,k,a.order,a.near,a.pec_robin,a.direct)
    assembly=time.perf_counter()-t
    out,diag=solve(mat,x,normal,reg,w,media,k,a.pec_robin,a.direct)
    a.out.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(str(a.out)+'.npz',**out)
    rec=dict(**vars(a),assembly_s=assembly,wall_s=time.perf_counter()-t,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,checks=diag,physical_edges=len(edges),panels=len(pp),nodes=len(x),projected_tips=nproj,gap_limited_faces=gap_hits)
    Path(str(a.out)+'.json').write_text(json.dumps(rec,indent=2,default=str)+'\n');print(rec,flush=True)
