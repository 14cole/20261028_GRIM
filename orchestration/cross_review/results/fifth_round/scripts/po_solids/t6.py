"""t6.py TREE SEED0 COUNT [SECONDS] [split|whole] [radius]: random rockets: nose and a tube that is one solid with its fins, as CAD writes it (thin fins, flat sides of two triangles, tube in long triangles). Is the outline the body's or does it go around a fin? With radius only the radius counts: main takes the longest solid only, so its outline is shorter"""
from bod import *
def finned2(line,row_,centers,half,n,a=0.,span=.1,s_top=0.,s_bot=0.,step=None):
    """revolved line whose facets between centers-half and centers+half (radians) in this row grow out by span; the fin's top edge moves by s_top along z, its bottom edge by s_bot"""
    line=rows(line,step); c=np.mod(np.asarray(centers),2*np.pi); base=np.mod(2*np.pi*np.arange(n)/n+a,2*np.pi); base=base[(np.abs((base[:,None]-c+np.pi)%(2*np.pi)-np.pi)>1.6*half).all(1)]
    turn=np.sort(np.r_[base,np.mod(c-half,2*np.pi),np.mod(c+half,2*np.pi)]); nxt=np.roll(turn,-1); mid=np.mod(turn+np.mod(nxt-turn,2*np.pi)/2,2*np.pi); isfin=(np.abs((mid[:,None]-c+np.pi)%(2*np.pi)-np.pi)<.1*half).any(1); m=len(turn)
    at=np.stack([line[:,None,0]*np.cos(turn),line[:,None,0]*np.sin(turn),np.repeat(line[:,1:],m,1)],-1); a0,b0,c0,d0=at[:-1],np.roll(at,-1,1)[:-1],at[1:],np.roll(at,-1,1)[1:]; keep=np.ones(a0.shape[:2],bool); keep[row_,isfin]=False
    out=[np.stack([a0,c0,d0],2)[keep],np.stack([a0,d0,b0],2)[keep]]
    for k in np.flatnonzero(isfin):
        q=[a0[row_,k],c0[row_,k],d0[row_,k],b0[row_,k]]; w=np.array([math.cos(mid[k]),math.sin(mid[k]),0]); s=[s_top,s_bot,s_bot,s_top]; p=[x+span*w+np.array([0,0,e]) for x,e in zip(q,s)]
        out.append(np.array([[p[0],p[1],p[2]],[p[0],p[2],p[3]]]+[f for i in range(4) for f in ([q[i],q[(i+1)%4],p[(i+1)%4]],[q[i],p[(i+1)%4],p[i]])]))
    t=np.concatenate(out); area=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1); t=t[area>1e-14]
    return t if np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()>0 else t[:,::-1]
def design(rng):
    u=rng.uniform; L=u(1,4); R=u(.03,.06)*L; H=L-u(3,6)*R; c=u(.8,3.5)*R; z1=u(0.02,.3)*(H-c); z2=z1+c; N=int(rng.choice([3,4,4,4,6,8])); th=u(.02,.08)*R*1.; span=u(.6,2.)*R; s_top=-u(0,.7)*c; s_bot=u(-.4,.2)*c; s_bot=min(s_bot,c+s_top-.15*c); n=int(rng.choice([24,36,48,72])); step=rng.choice([None,.08*L]); a0=u(0,360)
    return dict(L=L,R=R,H=H,z1=z1,z2=z2,N=N,th=th,span=span,s_top=s_top,s_bot=s_bot,n=n,step=step,cen=np.radians(a0+360*np.arange(N)/N))
def build(d,split=True):
    L,R,H=d['L'],d['R'],d['H']; nose=ogive(L,R,L-H,12); low=[(R,d['z2']),(R,d['z1']),(R,0),(0,0)]; line=[(0,H),(R,H),*low] if split else [*nose,*low]; front=[*nose,(0,H)]
    g=rows(line,d['step']); 
    # the row of the fins must stay one piece from root end to root end
    line2=[]; lz=np.array(line)
    for p,q in zip(lz[:-1],lz[1:]): 
        line2+= [tuple(p)] if abs(p[1]-d['z2'])<1e-12 and abs(q[1]-d['z1'])<1e-12 else [tuple(x) for x in rows([p,q],d['step'])[:-1]]
    line2+= [tuple(lz[-1])]; z=np.array(line2)[:,1]; j=int(np.flatnonzero((np.abs(z[:-1]-d['z2'])<1e-12)&(np.abs(z[1:]-d['z1'])<1e-12))[0])
    F=finned2(line2,j,d['cen'],d['th']/2/R,d['n'],.013,d['span'],d['s_top'],d['s_bot']); return ([('body',rev(front,36,3),front)] if split else [])+[('body',F,line)]
if __name__=="__main__":
    s0,cnt=int(sys.argv[2]),int(sys.argv[3]); secs=float(sys.argv[4]) if len(sys.argv)>4 else 90.; only='radius' in sys.argv; kinds=[k for k in sys.argv[5:] if k!='radius'] or ['split']; t0=time.time(); print(TREE); 
    for kind in kinds:
        bad=n=0; ref=0
        for seed in range(s0,s0+cnt):
            if time.time()-t0>secs: break
            d=design(np.random.default_rng(seed)); parts=build(d,kind=='split'); T=np.concatenate([p[1] for p in parts]); n+=1
            try: b=rb.find_round_body(MeshShape(np.asarray(T,np.float32).astype(float)).triangles)
            except Exception as e: ref+=1; print(seed,kind,type(e).__name__,str(e)[:100]); continue
            if b is None: ref+=1; print(seed,kind,'no round body'); continue
            w=b.outline[:,0].max(); wrong=w>1.02*d['R'] or not only and np.ptp(b.outline[:,1])<.98*d['L']; bad+=wrong
            if wrong: print(f"{seed:4d} {kind} WRONG: outline {np.ptp(b.outline[:,1]):.2f} of {d['L']:.2f} m long, radius {1e3*w:.0f} mm, body {1e3*d['R']:.0f}, tips {1e3*(d['R']+d['span']):.0f}; {d['N']} fins {1e3*d['th']:.1f} mm thick, root {1e3*(d['z2']-d['z1']):.0f}, span {1e3*d['span']:.0f}; tube of {d['n']} sides{', long triangles' if d['step'] is None else ''}; shown {b.shown:.2f}, taken out {len(getattr(b,'drawn',()))} of {len(T)}",flush=True)
        print(f'=== {kind}: {bad} of {n} wrong, {ref} refused or none, {time.time()-t0:.0f} s',flush=True)
