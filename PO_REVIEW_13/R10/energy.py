"""Replace only the radiation part and compare the resulting paired fields."""
from radiate import HERE,field,whole,np,sys,time,resource,Path
def run(root):
    p,ix,_,_=field.geo()
    k=2*np.pi*10/.299792458
    b,c=field.drive(p,ix,k,6,np.arange(0,90,5))
    R=[np.load(Path(root)/f'rad{x}.npy') for x in [320,364]]
    print('Gram refinement',whole.relative(R[0],R[1]),flush=True)
    for n in [2,3,4,5]:
        rule=f'{n}46'
        Z=np.load(Path(root)/f'm{rule}_10000.npy')
        results=[];stats=[];times=[];power=[]
        start=time.process_time()
        for i,H in enumerate([-Z.imag,*R]):
            d=[]
            t=time.process_time()
            x=whole.solve(Z.real-1j*H,b,d)
            times.append(time.process_time()-t)
            stats.append(d[0])
            v=-2*np.sum(c*x,0)/(96*4*np.pi)
            results.append(np.tile(v.reshape(18,3,2),(4,1,1)))
            for h in [-Z.imag,*R]:
                power.append(np.sum(x.conj()*(h@x),axis=0).real.reshape(18,3,2))
        e=whole.relative(-Z.imag,R[1])
        power=np.array(power).reshape(3,3,18,3,2)
        np.savez_compressed(HERE/f'a{n}.npz',amps=results,diag=stats,solve_s=times,
           cpu=time.process_time()-start,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
           gram=whole.relative(R[0],R[1]),matrix=e,power=power,far=n)
        print(n,e,'power ratio',power[0,0,0,-1]/power[0,2,0,-1],
              'VV HH',10*np.log10(4*np.pi*abs(results[-1][0,-1])**2),'cond',d[0][0],flush=True)
if __name__=='__main__':run(sys.argv[1])
