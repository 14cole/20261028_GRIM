"""Independent candidate micro-tests. Score each on an isolated copy of the edited routine."""
import numpy as np
from scipy.integrate import quad_vec
from scipy.special import hankel2
from fast import *
def close(a,b):
    np.testing.assert_allclose(a,b,atol=2e-13,rtol=1e-11)
def points():
    close(g._points_close((1,1),(1.0002,1.0002),.0003),True)
    close(g._points_close((1,1),(1,1.00031),.0003),False)
    close(g._linear_node_snap_key(np.array([2.,-3.]),.01),[200,-300])
    close(g._discretize_primitive(np.array([3.,7.]),np.array([7.,-1.]),2),[[3,7],[5,3],[7,-1]])
def material():
    close(g._q_plus_beta('TE',2.,3.,4.,9.),2.)
    close(g._q_plus_beta('TM',2.,3.,4.,9.),3.)
    close(g._causal_medium_index(-4.,-9.),-6.)
    close(g._impedance_to_admittance(1-1j),.5+.5j)
    close(g.MaterialLibrary.from_entries([['8','linear','0','0','200','0']],[],'.').get_impedance(8,3.),100)
    close(g.sheet_junction_nu(3.),1/3)
    close(tl.jump_bounds(4.),[.75,0])
    close(tl.jump_bounds(.2),[0,.8])
def segment():
    for a,b,c,d,r in [([2,2],[5,6],[3,5],[6,9],1.),([0,1],[4,1],[2,2],[3,5],1.)]:
        for f in (s.segment_distance,s.projection_distance):close(f(a,b,c,d),r)
    close(s.segment_distance([1,1],[4,3],[2,3],[3,0]),0.)
def wedge():
    from scipy.optimize import brentq
    # Matching sine modes at a two-material conducting wedge.
    a,b=np.pi,np.pi/2
    fun=lambda v:np.cos(a*v)*np.sin(b*v)+4*np.sin(a*v)*np.cos(b*v)
    close(g._wedge_exponent([(a,1),(b,4)],True,'TM'),brentq(fun,.5,.95))
    close(g._grading_level_limit(.01,.0001,.5),6)
def moments():
    x,w=np.polynomial.legendre.leggauss(32);w=w/2
    for p in [2,3]:
        y=np.r_[0,1,np.arange(1,p)/p]
        ph=np.array([np.prod([((x+1)/2-a)/(t-a) for a in y if a!=t],axis=0) for t in y])
        close(basis._reference_mass(p),(ph*w)@ph.T)
        for k in [.003,2.7,18.]:
            got=basis.plane_wave_moments(np.array([[1.,2.]]),np.array([[.4,.3]]),np.array([.5]),k,np.array([[.6,.8]]),p)
            close(got[0,:,0],.5*ph@(w*np.exp(1j*k*(2.2+.24*x))))
def kernels():
    r=np.array([.001,.1,.9])
    for k in [2.3,3-.7j]:
        a,b=pq._kernels(k,r,True,None)
        close(a,.25j*hankel2(0,k*r));close(b,.25j*k*hankel2(1,k*r))
    r=np.array([.006,1.7])
    a,b=kernel.sinc_and_derivative(r)
    close(a,np.sinc(r/np.pi));close(b,(np.cos(r)-np.sinc(r/np.pi))/(2*r))
    ids=np.array([1,3,5]);close(np.arange(8)[kernel._load_rows(ids)],ids)
def nodes():
    for t,w in [op._quadrature_nodes(8),op._graded_angular_rule(.63+.01j)]:
        close([w.sum(),t@w,(t**3)@w],[1,.5,.25])
    x,y,w=pq._nodes(14,True)
    close([sum(w),w@x,w@y,w@(x**2*y)],[1,.5,.5,1/6])
    close(pq._log_monomials()[:2,:2],[[-1.5,-.75],[-.75,-7/16]])
def poles():
    close(op._bernstein_rho(1.5),2+np.sqrt(3))
    close(op._touching_angular_poles(np.array([3.,4.]),np.array([1.,2.])),[(11+2j)/5,(11+2j)/25])
def selfblock():
    # Integrate the two triangles by separation u. Two Gauss points
    # exactly integrate the degree-2 product in the remaining coordinate.
    for k in [1.1,1.8-.4j]:
        def D(u):
            y=.5*(1-u)*(1+np.array([-1.,1.])/np.sqrt(3))
            x=u+y
            a=np.array([1-x,x]);b=np.array([1-y,y])
            return (1-u)*.5*(a@b.T+b@a.T)*.25j*hankel2(0,k*u)
        close(op._single_layer_self_blocks_exact_many([1.],k)[0],quad_vec(D,0,1,epsabs=2.e-14,epsrel=1.e-13)[0])
groups={points:['geometry.py'],material:['geometry.py','formulations/thin_layer.py'],segment:['assembly/separation.py'],
        wedge:['geometry.py'],moments:['basis.py'],kernels:['assembly/kernels.py','polynomial_quadrature.py'],
        nodes:['operators.py','polynomial_quadrature.py'],poles:['operators.py'],selfblock:['operators.py']}
if __name__=='__main__':
    import fast
    from ghost_backend.twod import geometry as g,operators as op,polynomial_quadrature as pq,basis
    from ghost_backend.twod.formulations import thin_layer as tl
    from ghost_backend.twod.assembly import kernels as kernel,separation as s
    for f in groups:f();print('clean',f.__name__,flush=True)
    if 'run' not in sys.argv:sys.exit()
    cases=[m for p in ['cases.jsonl','extra.jsonl'] for m in map(json.loads,(here/p).read_text().splitlines())]
    fast.funcs={m['file']:[] for m in cases}
    clear=[]
    for obj in gc.get_objects():
        if isinstance(obj,types.FunctionType):
            name=obj.__code__.co_filename
            f=name[len(str(root))+1:]
            if name.startswith(str(root)+'/') and f in fast.funcs:fast.funcs[f].append(obj)
        elif type(obj).__name__=='_lru_cache_wrapper' and getattr(obj,'__module__','').startswith('ghost_backend'):clear.append(obj)
    for m in cases:
        if len(sys.argv)>2 and m['i']!=int(sys.argv[2]):continue
        tests=[t for t,v in groups.items() if m['file'] in v]
        if not tests:continue
        pid=os.fork()
        if not pid:
            for t in clear:t.cache_clear()
            try:fast.swap(m)
            except ValueError:os._exit(0)
            for test in tests:
                try:test()
                except Exception as e:
                    print(m['i'],test.__name__,type(e).__name__,flush=True)
                    break
            os._exit(0)
        assert os.waitpid(pid,0)[1]==0
