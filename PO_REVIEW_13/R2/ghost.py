"""Evaluate the selected pair from GHOST's pinned modal operators at fixed coordinates."""
from modes import np,mf,HERE,PREV,EL,MHz,time,resource,sys
import control
from ghost_backend.bor import solver as bor

def both(f,p):
    with np.load(PREV/f'R2/cfie_10_{p}.npz') as z:
        nodes=z['points']
    s=bor._prepared_surface(nodes,f*1.e9,gauss_order=bor.FAR_GAUSS_ORDER)
    m=6
    theta=90-EL[::-1]
    phase=np.exp(4j*np.pi*f/mf.C0*1.2192*np.sin(np.radians(EL)))[:,None]
    try:
        s.enable_streaming(m,efie=True,mfie=True,workers=1,mode_block=1,tile_budget_gb=.12)
        s.prepare_operators(m,efie=True,mfie=True,ibc=False,workers=1)
        mask=s.basis_mask(m)
        E=s.assemble_mode(m,m)
        H=s.assemble_mfie_mode(m,m,scale=bor.ETA0)
        fields=[]
        for tag,alpha in [('C',.5),('E',1.)]:
            a=(alpha*E+(1-alpha)*H)[np.ix_(mask,mask)]
            b=s.rhs_vv_hh_batch(m,theta,efie_scale=alpha,mfie_scale=(1-alpha)*bor.ETA0)
            lu,piv,info=mf.zgetrf(a)
            assert info==0
            X,info=mf.zgetrs(lu,piv,b[mask])
            assert info==0
            rc,info=mf.zgecon(lu,np.linalg.norm(a,1))
            assert info==0
            residual=np.linalg.norm(a@X-b[mask])/np.linalg.norm(b[mask])
            full=np.zeros_like(b)
            full[mask]=X
            value=2*s.farfield_vv_hh_batch(m,full,theta).T[::-1]*phase
            if f==10.:
                with np.load(PREV/f'R2/{tag.lower()}fie_10_{p}.npz') as z:
                    print(tag,'replay',abs(z['increments'][6]-value).max(),flush=True)
                    np.testing.assert_allclose(z['increments'][6],value,atol=1.e-8,rtol=1.e-7)
            fields.append(dict(amp=value,cond=1/rc,residual=residual,n=len(nodes),dim=len(a),nodes=nodes))
            del a,lu
    finally:s.close_streaming()
    return fields

def run(p):
    vals={}
    for f in [10000.,*MHz[MHz!=10000.]]:
        t,w=time.process_time(),time.perf_counter()
        fields=both(f/1000,p)
        timing=dict(cpu_s=time.process_time()-t,wall_s=time.perf_counter()-w,
            peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
        print(f,p,timing,[v['cond'] for v in fields],flush=True)
        for v in fields:v.update(timing)
        vals[f]=fields
    for j,tag in enumerate(('C','E')):
        v=vals[10000.][j]
        data={field:np.stack([vals[f][j][field] for f in MHz]) for field in v if field!='nodes'}
        np.savez_compressed(HERE/f'{tag}{p}.npz',MHz=MHz,el=EL,order=6,nodes=v['nodes'],**data)
if __name__=='__main__':run(int(sys.argv[1]))
