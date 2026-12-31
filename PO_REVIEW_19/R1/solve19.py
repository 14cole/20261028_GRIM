"""Exact angular folding, compressed interactions, independent interior equations."""
from project19 import *
from surface19 import physical

# Preserve R15's incident, radiation, test scaling and four-sector reciprocal
# product algebra. Customize the cross term and cache. All constraints retained.
LINKS="""
    P,O,hold=randoms(h,K)
    # Every displaced wall flux maps to one meridian coordinate plus phase.
    target,inv=np.unique(touched%h,return_inverse=True)
    h0=len(target)
    thin=min(RANK,h)
    r=thin+h0
    def extend(B,m):
        U=np.zeros((r,n),complex)
        U[:thin,:K]=B
        U[thin+inv,K+np.arange(q)]=np.exp(-2j*np.pi*m*(touched//h)/M)/k
        return U
    def link(cross,m):
        Q,B,err=factor(out,m,h,K,P,hold)
        assert Q.shape==(h,thin) and B.shape==(thin,K)
        assert err<2.e-8,(m,err)
        F=np.zeros((h,r),complex)
        F[:,:thin]=Q
        F[target,thin+np.arange(h0)]=1.
        ranks.append([m%M,thin,err])
        return F,extend(B,m)
    def stash(cross,m,x,y,U):
        with path(out,m).open('wb') as f:
            for z in [x,y,U[:thin,:K]]:np.ascontiguousarray(z).tofile(f)
    def take(cross,m):
        with path(out,m).open('rb') as f:
            rd=lambda a,b:np.fromfile(f,dtype=complex,count=a*b).reshape(a,b)
            x=rd(h,active)
            y=rd(h,r)
            U=extend(rd(thin,K),m)
            assert f.read()==b''
        return x,y,U
"""
def program():
    src=inspect.getsource(connected.run)
    def replace(old,new):
        nonlocal src
        assert src.count(old)==1,old
        src=src.replace(old,new)
    src=src[:src.index('    def loadmat(')]+LINKS+src[src.index('    def project('):]
    replace('range(49)','range(M//2+1)')
    replace('m not in (0,48)','m not in (0,M//2)')
    replace("with (out/'wall').open('rb') as wall,(out/'cross').open('r+b') as cross:",
            "cross=None\n    with (out/'wall').open('rb') as wall:")
    replace('b=waves(out,p,i,k,loc,d,e,len(ids))','active=nc+nprobe\n    b=waves(out,p,i,k,loc,d,e,0)')
    replace('x=sol[:,:allcols];y=sol[:,allcols:]','x=sol[:,:active];y=sol[:,active:]')
    replace('v[m%4]-=','v[m%4,:,:active]-=')
    replace('field[j]+=','field[j,:op.shape[1]-nc]+=')
    replace('wflux=x-y@(U@arm_x[m%4])','wflux=-y@(U@arm_x[m%4])\n            wflux[:,:active]+=x')
    replace("physical=geometry.physical if case=='A' else drawing.physical","physical=surface")
    replace('dest=HERE if name in (\'center\',\'offset\',\'compact\') else HERE.parent/\'R5\'',"""dest=destination
    data.update(case=drawing_case,name=drawing_case,grid=np.array([M,L,meta['n'],meta['span_cells'],M//96]))
    data['left_E']=left[[0,2],:,:nprobe]
    data['return_disk']=sum(path(out,m).stat().st_size for m in range(M))+(out/'wall').stat().st_size
    data['steps']=steps
    data['solve_cost']=elapsed(cpu,w)
    data['compact']=compact""")
    replace("dest/(name+'.npz')","dest/((name if compact else drawing_case)+'.npz')")
    return src
def solve(out,case,compact=False):
    name='compact' if compact else 'standard'
    a=np.load(out/'wall_info.npz')
    b=np.load(out/'cross_info.npz')
    assert a['h']==b['h'] and b['case']==case
    np.savez(out/'built.npz',name=name,disk=a['disk']+b['disk'],wall=a['cost'],
             cost=[*(a['cost']+b['cost'])[:2],max(a['cost'][2],b['cost'][2])])
    env=vars(connected).copy()
    env.update(path=path,randoms=randoms,RANK=RANK,factor=factor,destination=HERE,
               drawing_case=case,vehicle=lambda n:draw(case),surface=physical)
    exec(program(),env)
    with patch.object(geometry,'physical',physical):
        env['run'](out,name)
if __name__=='__main__':solve(Path(sys.argv[1]),sys.argv[2])
