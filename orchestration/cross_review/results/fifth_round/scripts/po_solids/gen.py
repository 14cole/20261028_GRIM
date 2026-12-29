"""gen.py TREE SEED0 COUNT [SECONDS] [show]: random CAD-like rockets: hollow tubes, shoulders, couplers, centering rings, motor tube, nozzle, chamfered bands, boat tails, stacked sleeves, grooves, inner parts longer than outer ones,
fins thin or thick, lugs, conduits, slender or fine triangles, inches or meters, turned, moved, single precision. Truth: raster and flood fill."""
from bod import *
T00=time.time()
if __name__=="__main__": s0,cnt=int(sys.argv[2]),int(sys.argv[3]); secs=float(sys.argv[4]) if len(sys.argv)>4 else 95.
def rocket(rng):
    u,ch=rng.uniform,rng.choice; L=u(.8,3.); R=u(.03,.08)*L; m=int(rng.integers(1,4)); cuts=np.sort(u(.25,.8,m))[::-1]
    while m>1 and np.min(-np.diff(cuts))<.1: cuts=np.sort(u(.2,.85,m))[::-1]
    H=[c*L for c in cuts]; H=[min(H[0],L-1.5*R)]+H[1:]; lows=H+[0.]; wall=ch([.0012,.002,.004,.01])*L; hollow=rng.random()<.6; open_=hollow and rng.random()<.5; said=[f'L {L:.2f} R {R:.3f}']; parts=[]
    sides=lambda: int(ch([12,16,24,30,36,48,72])); st=lambda: ch([None,.05*L,.02*L]); add=lambda kind,line,**k: parts.append((kind,rev(line,k.get('n') or sides(),k.get('a',u(0,30)),k.get('step',st())),line)); eps=1e-9
    tip=ogive(L,R,L-H[0],int(rng.integers(5,20))); 
    if rng.random()<.2: tip=[(0.,L),(.3*R,L-.0*R),(R,H[0])]; said.append('blunt cone')
    ri=R-wall; play=ch([0,1e-4,5e-4])*L if rng.random()<.6 else 0.; sh=u(.3,1.)*R
    # nose with a shoulder that goes into the first tube, or flat
    if hollow or rng.random()<.5: plug=(ri if hollow else .7*R)-play; nose=[*tip,(plug,H[0]),(plug,H[0]-sh),(0.,H[0]-sh)]; said.append(f'shoulder, play {1e3*play:.1f} mm')
    else: nose=[*tip,(0.,H[0])]; plug=None
    add('body',nose)
    rad=[R]+[R if rng.random()<.6 else R*u(.75,1.3) for _ in range(m)]
    for k in range(m):
        hi,lo=H[k],lows[k+1]; r=rad[k+1] if k else R; rad[k+1 if k else 1]=r
        r=R if hollow else r
        if hollow:
            add('body',tube(ri,R,lo,hi)); 
            if k<m-1: c=ri-play; add('in',tube(c-wall,c,lo-.6*R,lo+.6*R)); said.append('coupler')
        else:
            line=[(0.,hi),(r,hi),(r,lo),(0.,lo)]
            if k==0 and plug is not None: line=[(0.,hi-sh-play),(.7*R,hi-sh-play),(.7*R,hi),(r,hi),(r,lo),(0.,lo)]
            add('body',line)
        said.append(f'{"hollow" if hollow else "solid"} {hi:.2f}-{lo:.2f} r {r:.3f}')
    rl=R if hollow else r
    if hollow:
        if open_:
            z=u(.02,.35)*H[-1]; z=max(z,.02*L); add('body',[(0.,z+.01*L),(ri-play,z+.01*L),(ri-play,z),(0.,z)]); said.append(f'open rear, bulkhead at {z:.2f}')
            if rng.random()<.6: rm=u(.3,.7)*R; add('body',tube(rm-min(wall,.3*rm),rm,u(.0,.6)*z,z)); said.append(f'motor tube r {rm:.3f}')
        else: add('body',[(0.,.02*L),(ri-play,.02*L),(ri-play,0.),(0.,0.)]); said.append('rear plug')
        if rng.random()<.5: rm=.5*R; add('in',[(0.,H[0]-1.2*R-.02*L),(rm,H[0]-1.2*R-.02*L),(rm,.4*H[0]),(0.,.4*H[0])]); said.append('payload')
    if not open_ and rng.random()<.4:      # nozzle, thin or full
        a,b,w,l=u(.2,.5)*rl,u(.4,.9)*rl,ch([.002,.005])*L,u(.03,.1)*L
        if rng.random()<.5: add('body',[(a,0),(b,-l),(b-w,-l),(a-w,0),(a,0)]); said.append('thin nozzle')
        else: add('body',[(0,0),(a,0),(b,-l),(0,-l)]); said.append('full nozzle')
    for _ in range(int(rng.integers(0,4))):  # bands on the last tube or the first, with square, chamfered or feathered ends
        k=int(rng.integers(m)); hi,lo=H[k],lows[k+1]; r=R if hollow or k==0 else rad[k+1]; w=u(.01,.5)*(hi-lo); at=u(lo+.004*L,hi-w-.004*L); t=10**u(-3.4,-1.9)*L; kind=ch(['square','chamfer','feather','cone']); off=ch([0,0,2e-4,1e-3])*L; c=min(.45*w,u(.5,4)*t)
        if t<=off+4e-4*L: off=0.
        if any(b[0]<at+w+.006*L and at<b[1]+.006*L and b[2]==k for b in [q for q in said if isinstance(q,tuple)]): continue
        P={'square':tube(r+off,r+t,at,at+w),'chamfer':[(r+off,at+w),(r+t,at+w-c),(r+t,at+c),(r+off,at),(r+off,at+w)],'feather':[(r,at+w),(r+t,at),(r,at),(r,at+w)],'cone':[(r+off,at+w),(r+.3*t+off,at+w),(r+t+off,at),(r+off,at),(r+off,at+w)]}[str(kind)]
        add('body',P); said.append((at,at+w,k)); said.append(f'{kind} band {1e3*t:.1f} mm at {at:.2f}-{at+w:.2f} off {1e3*off:.1f}')
    many=int(ch([0,0,3,4,6,8,12,16])); th=ch([.001,.003,.006])*L
    if many: root,span=u(.05,.3)*H[-1],u(.5,2.5)*R; z0=u(0,.3)*(H[-1]-root); sw=u(-.3,.3)*root; parts+=[('fin',fin(R if hollow else rl,360*q/many+7,z0,root,span,th,.5*root,sw,.0 if rng.random()<.3 else .05*R),None) for q in range(many)]; said.append(f'{many} fins {1e3*th:.1f} mm')
    if rng.random()<.3: w=.1*R; parts.append(('fin',prism([(R*.99,.1*H[0]+.05*L),(R*.99,.8*H[0]),(R+w,.8*H[0]),(R+w,.1*H[0]+.05*L)],-w,w,33.),None)) if m==1 else None; said.append('conduit' if m==1 else '-')
    return parts,', '.join(q for q in said if isinstance(q,str)),L
if __name__=='__main__':
    print(TREE,'seeds',s0,'on'); good=0; done=0; kinds={}
    for seed in range(s0,s0+cnt):
        if time.time()-T00>secs: break
        rng=np.random.default_rng(seed); 
        try: parts,said,L=rocket(rng)
        except Exception as e: print(seed,'my generator',type(e).__name__,e); continue
        way=int(rng.integers(3)); q=rng.normal(size=4); q/=np.linalg.norm(q); w,x,y,z=q; M={0:np.eye(3),1:np.array([[0,0,1.],[1,0,0],[0,1,0]]),2:np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])}[way]; mv=rng.uniform(-3,3,3)*L*(rng.random()<.5)
        r=judge(f'{seed}',parts,say=False,move=(M,mv)); done+=1
        ok='said' not in r and r['off']<=.004 and not sum(r['cross']) and r['twice']<=.01 and r['lost']<=.01; good+=ok
        if not ok: told(r); print('      ',said,flush=True)
    print(f'=== {good} of {done} right, {time.time()-T00:.0f} s')
