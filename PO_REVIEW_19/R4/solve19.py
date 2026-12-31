"""Stream the assembly into the Round 18 trial in memory, one vehicle per process."""
from drawing19 import *
import inspect,time
import shell18 as shell
fit=old.geo.module(PREV/"R4/coupled.py")
from shell18 import ds,band,run
from band import finer
long=ds.long

def change(s,needle,subst):
    assert s.count(needle)==1,needle
    return s.replace(needle,subst)

def prepare(tag):
    case=tag[0]
    long.radius=long.g.skin=radius
    long.profile=long.g.profile=profile
    long.g.CASES['full']=(4,[(12+90*j,*FINS[case]) for j in range(4)])
    long.g.TIP_MM=TIP*1000/long.factor
    shell.FREQ[tag]=float(tag[1])
    shell.sites=sites
    shell.setup=lambda case:band.setup()
    # The full matrix is never written to disk. R18 changed the high,
    # near and far rules only for the band interactions.
    src=change(band.SOURCE,'fw.q7,fw.quad(5),fw.quad(12)','far19,fw.quad(6),fw.quad(16)')
    ds.far19=finer.far_rule()
    src=change(src,'    z=np.zeros((count,4,count),complex)','''    validate19(t,ed,N,U,k)
    z=np.zeros((count,4,count),complex)''')
    def install(mode,work):
        assert mode=='read'
        exec(src,vars(ds))
    band.disk=install

def fitter(tag):
    # Use the R18 implementation with the in-memory sector matrices.
    src=inspect.getsource(fit.fit_space)
    src=change(src,"np.load(work/f'Z{j}.npy',mmap_mode='r')",'work[j]')
    src=change(src,"[('W1','weak','strong'),('half',),('near',)]","[('W1','strong')]")
    src=change(src,"k=='W1' and tag=='center' and ((label=='T8' and j==0) or (label=='G12' and j==1))",
           "tag=='D5' and ((k=='W1' and label=='T12' and j==0) or (k=='strong' and label=='G12' and j==1))")
    local={}
    exec(src,{**vars(fit),'TESTS':TESTS},local)
    return local['fit_space']

def run19(work,tag,dry=False):
    assert tag in TAGS
    prepare(tag)
    fn=fitter(tag)
    state={}
    def validate(t,ed,N,U,k):
        split=ds.split
        root,xyz=ds.geo.junction(t,ed)
        state.update(t=t,ed=ed,N=N,root=root,root_xyz=xyz,points=split.points,
                     sides=split.sides,ratio=split.ratio,mask=split.mask,loc=sites(tag[0]))
        assert abs(k-2*np.pi*float(tag[1])/.299792458)<1.e-11
        check(state,tag[0])
        for label in SPACES:
            E,maps,_=fit.basis(state,label[0])
            qs,dev=fit.sectors(U,E,maps[label[1:]])
            assert 4*qs[0].shape[1]=={'T12':13056,'G12':15288}[label]
            assert dev<1.e-10
        print('drawing',tag,t.shape,N,k,flush=True)
        if dry:raise SystemExit
    ds.validate19=validate
    def finish(probe,U,bands,drives,fixed,start,cpu,bc,err,audits,assembly):
        assert len(bands)==4 and len(probe.checks)==81 and max(probe.checks)<1.e-8
        assert probe.steps==list(range(41))
        probe.F=None;probe.ss=None
        state.update(case=tag[0],tag=tag,GHz=float(tag[1]),labels=SPACES,variants=list(TESTS),
            body_cond=bc,projected_error=err,audit=audits,window_check=ds.window_check,
            orders=sys.modules["probe18"].ORDERS,modes=probe.signed,adjoint=probe.checks,cost=probe.cost,incident=probe.inc,
            fixed=fixed,cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-start,
            peak_MiB=fit.memory(),band_cpu=assembly)
        obs=dict(H=probe.H,b=probe.b)
        print('fit starting',tag,state['cpu_s'],state['peak_MiB'],flush=True)
        st=fit.now()
        z=dict(state,drives=np.array(drives))
        for label in SPACES:
            ans=fn(z,U,state['t'],obs,bands,label,tag[0],tag)
            state.update({label+'_'+key:value for key,value in ans.items()})
        state['sweep']=[*(fit.now()-st),fit.memory()]
        folder=HERE if tag[0]=='D' else HERE.parent/'R5'
        np.savez_compressed(folder/(tag+'.npz'),**state)
        if tag=='O5':
            # Isolate the incremental cost per setting in a fresh process.
            # Scratch export and isolated measurements follow both timers.
            from scipy.sparse import save_npz
            np.savez(work/'operator.npz',**z)
            np.savez(work/'interior.npz',**obs)
            for j in range(4):
                np.save(work/f'Z{j}.npy',bands[j])
                save_npz(work/f'U{j}.npz',U[j].tocsr())
        print('finished',tag,state['sweep'],flush=True)
    ds.finish19=finish
    src=inspect.getsource(shell.complete)
    src=src[:src.index('    probe.save(work17')] + """    finish19(probe,U,bands,drives,fixed,start,cpu,bc,err_t,audits,assembly)
    raise SystemExit
'''
    exec(src,vars(ds))
    run.solve.run(6,16,'cross')
"""
    local={}
    exec(src,vars(shell),local)
    local['complete'](work,tag,tag[0])

if __name__=='__main__':run19(Path(sys.argv[1]),sys.argv[2],len(sys.argv)>3)
