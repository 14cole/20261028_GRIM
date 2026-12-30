"""One representative call per process for memory and cost on the longest span."""
from family import *
s=34
g.CASES['full']=(4,[(12+90*i,s,5,27,0) for i in range(4)])
method=sys.argv[2]
def go():
    if method=='rule':
        return [fast.fixed.compress.run(n,3,8,all_angles=True,cap2=4)['amp'] for n in (2,3)]
    with tab.tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'test.stl'
        tab.stl(p,g.exterior('full',3))
        m=tab.m.estimate_body_from_mesh(p,units='meters',output_grim=p.with_suffix('.grim'),
            frequencies_ghz=[3.],azimuths_deg=g.AZ,elevations_deg=g.EL,round_body=method=='option')
        return [np.load(m['output'])['rcs_complex'][:,:,0,:2]]
t=time.process_time(),time.perf_counter()
result=go()
timing=[time.process_time()-t[0],time.perf_counter()-t[1],resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
with np.load(HERE/'span_34.npz') as a:
    for m,amp in zip(['band2','band3'] if method=='rule' else [method],result):
        np.testing.assert_allclose(a[m],amp,atol=2e-11,rtol=1e-10)
(HERE/('isolated_'+method+'.csv')).write_text('method,cpu_s,wall_s,peak_MiB\n'+method+','+','.join(map(str,timing))+'\n')
