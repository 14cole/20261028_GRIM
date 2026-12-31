"""Hard round-end equations and a row-scaled interior fit on the triangular band."""
import resource,sys,time
from scipy.linalg import lu_factor,lu_solve,lstsq
from scipy.linalg.lapack import zgecon
from geometry18 import *
from settings import *
sys.path[:0]=[str(P.parent/'R3'),str(R16/'R1')]
from spaces import basis,idx,sectors,read
from reduced import residuals

def now():return np.array([time.process_time(),time.perf_counter()])
def memory():return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
def norm(x):return np.linalg.norm(x)
def rel(x,y):return norm(x-y)/norm(y)
def tall(A,d,C,b,D,weight,x,far,R):
    # Independent QR with column pivoting, all 108 incident columns.
    start=now()
    lhs=np.vstack((A/D[:,None],(2*weight)*C))
    rhs=np.vstack((d/D[:,None],(-2*weight)*b))
    y,_,rank,_=lstsq(lhs,rhs,lapack_driver='gelsy',check_finite=False)
    assert rank==A.shape[1]
    def outgoing(a):return np.sum(far*a,axis=0)
    results=[rel(x,y),rel(outgoing(x),outgoing(y)),rel(R@x,R@y),
             norm((lhs@x-rhs)-(lhs@y-rhs))/norm(rhs),rank,*(now()-start),memory()]
    assert max(results[:4])<1.e-5,results
    return results

def fit_space(z,U,t,obs,work,label,case,tag):
    start=now()
    E,maps,_=basis(z,label[0])
    qs,commute=sectors(U,E,maps[label[1:]])
    D=length(t,z['ed'],U[0],qs[0])
    groups=list(TESTS)
    nt=len(groups)
    out={'length':D,'commute':commute}
    fields=np.zeros((nt,4,108),complex)
    roots=np.zeros((nt,168,108),complex)
    # Mean square over XYZ, by sector, site and incident column.
    energy=np.empty((nt,4,85,108),float)
    surf=np.zeros((nt,4,108),float)
    base_surface=np.zeros((4,108))
    stats=np.zeros((nt,4,5))
    times=np.zeros((nt,4,2))
    setup=np.zeros((4,2))
    spectrum=[]
    cond=[]
    if case=='A':
        with np.load(R17/'R4'/(tag+'.npz')) as prior:
            hist=prior[label+'_E'][1]
    for j,q in enumerate(qs):
        tick=now()
        if j:np.testing.assert_allclose(length(t,z['ed'],U[j],q),D,rtol=1.e-11,atol=1.e-14)
        Z=np.load(work/f'Z{j}.npy',mmap_mode='r')
        A=q.conj().T@(q.T@Z.T).T
        del Z
        d=q.conj().T@z['drives'][j]
        far=q.T@z['drives'][-j]
        C=(q.T@obs['H'][j].T).T
        b=obs['b'][j]
        R=(U[j][idx(z['root'])].multiply(np.sign(z['root'])[:,None])@q).tocsr()
        fac=lu_factor(A,check_finite=False)
        rc,info=zgecon(fac[0],np.linalg.norm(A,1))
        assert info==0 and rc>0
        cond.append(1./rc)
        base_surface[j]=np.sum(abs(d/D[:,None])**2,axis=0)
        adjoint_rhs=norm(A.T@(d/(D[:,None]**2)).conj())
        setup[j]=now()-tick
        def record(k,x,r):
            i=groups.index(k)
            w=TESTS[k][0]
            delta=A@x-d
            scaled=delta/D[:,None]
            e=C@x+b
            # Opposite sector, ordinary transpose. Test against a separate
            # expression using physical fine coordinates on every column.
            value=-np.sum(far*x,axis=0)/(4*np.pi)
            val2=-np.sum(z['drives'][-j]*(q@x),axis=0)/(4*np.pi)
            far_error=rel(value,val2)
            fields[i,j]=value
            roots[i]+=R@x
            energy[i,j]=np.mean(abs(e.reshape(85,3,108))**2,axis=1)
            surf[i,j]=np.sum(abs(scaled)**2,axis=0)
            fit=rows(k)
            sr=norm(scaled-r)/norm(d/D[:,None])
            solve=norm(delta-D[:,None]*r)/norm(d)
            station=0.
            if w>0:
                H=C[fit]
                a=(2*w)**2
                gradient=(A.T@(scaled/D[:,None]).conj()).conj()+a*H.conj().T@e[fit]
                station=norm(gradient)/(adjoint_rhs+a*norm(H.conj().T@b[fit]))
                obj=surf[i,j]+a*np.sum(abs(e[fit])**2,axis=0)
                before=a*np.sum(abs(plain_e[fit])**2,axis=0)
                assert (obj<=before*(1.+1.e-5)+1.e-12).all(),(label,j,k,max(obj-before))
                out.setdefault('objective',np.zeros((nt,4,108)))[i,j]=obj
            else:
                if case=='A' and j==0:
                    out['sector_replay']=rel(e[144:],hist)
                    assert out['sector_replay']<2.e-6,(label,out['sector_replay'])
            stats[i,j]=[solve,sr,station,far_error,memory()]
            assert max(stats[i,j,:4])<1.e-5,(label,j,k,stats[i,j])
            return e

        tick=now()
        u=lu_solve(fac,d,check_finite=False)
        plain_e=record('plain',u,np.zeros_like(u))
        times[0,j]=now()-tick
        trace=[]
        for keys in [('W1','weak','strong'),('half',),('near',)]:
            tick=now()
            fit=rows(keys[0])
            weights=[TESTS[x][0] for x in keys]
            check,r,s=residuals(fac,C[fit],D,d,b[fit],weights)
            assert rel(check,u)<1.e-10
            trace.extend([s[0],s[-1]])
            for k in keys:
                weight=TESTS[k][0]
                x=lu_solve(fac,d+D[:,None]*r[weight],check_finite=False)
                record(k,x,r[weight])
                times[groups.index(k),j]=now()-tick
                if k=='W1' and tag=='center' and ((label=='T8' and j==0) or (label=='G12' and j==1)):
                    out['qr']=tall(A,d,C[fit],b[fit],D,weight,x,far,R)
                    print('QR',label,j,out['qr'],flush=True)
                tick=now()
        spectrum.append(trace)
        del A,fac,x,d,C,b,r
    amp=fields.sum(1)+np.broadcast_to(z['fixed'],(18,3,2)).reshape(1,108)
    if case=='A':
        with np.load(R17/'R6'/(tag+'.npz')) as old:
            out['replay']=[rel(amp[0],old[label+'_amp'][:18].ravel()),rel(roots[0],old[label+'_root'].reshape(168,108))]
            assert max(out['replay'])<2.e-6
    out.update(amp=amp,fields=fields,roots=roots,energy=energy,surface=surf,base_surface=base_surface,
               diag=stats,timing=times,setup=setup,spectrum=spectrum,condition=cond,total=now()-start)
    print('completed',case,tag,label,'CPU',round(out['total'][0],2),'memory',round(memory()),
          'retest',stats[:,:,:4].max((0,1)),flush=True)
    return out

def run(work,tag,case):
    start=now()
    z,U=read(work)
    assert z['GHz']==GHZ[tag]
    drawing_check(z,case)
    t=np.load(work/'raw_info.npz')['t']
    with np.load(work/'interior.npz') as a:obs=dict(a)
    np.testing.assert_array_equal(obs['loc'],sites(case))
    assert obs['H'].shape==(4,255,4938) and obs['b'].shape==(4,255,108)
    assert abs(obs['k']-2*np.pi*GHZ[tag]/.299792458)<1.e-10
    save={k:z[k] for k in ('root_xyz','root','ratio','ed','N','mask','points','sides','body_cond',
        'projected_error','window_check','audit','cpu_s','wall_s','peak_MiB','raw','GHz','fixed')}
    save.update({k:obs[k] for k in ('loc','adjoint','modes','orders','cost','incident')})
    save.update(labels=SPACES,variants=list(TESTS),tag=tag,case=case,t=t)
    for label in SPACES:
        r=fit_space(z,U,t,obs,work,label,case,tag)
        save.update({label+'_'+k:v for k,v in r.items()})
    save.update(sweep=[*(now()-start),memory()])
    path=P if case=='A' else P.parent/'R5'
    np.savez_compressed(path/(tag+'.npz'),**save)
    print(case,tag,'sweep',save['sweep'],flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),*sys.argv[2:])
