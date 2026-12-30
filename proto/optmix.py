"""FREDDY replay. Scores in dB units. x=first ingredient's volume fraction."""
import csv,sys,json
from pathlib import Path
sys.path.insert(0,'src/tools/FREDDY')
import ibc.compute as c
print(c.__file__,flush=True)
assert Path(c.__file__).resolve()==Path('src/tools/FREDDY/ibc/compute.py').resolve()
from ibc import design_search as ds
D=json.loads(Path('cases/optmix.json').read_text())
def study(j,k,metric='metal_loss_db',pol='te',target=-10,solver=ds,mode='worst',n=3,refine=False):
    prop=(metric=='property')
    enabled='tol' in j
    comps=[dict(file=f,parts=j.get('seed_share',.5) if f=='a' else 1-j.get('seed_share',.5),density=1.) for f in ('a','b')]
    bounds=j.get('bounds',[[0.,1.],[0.,1.]])
    if prop:
        goal={name:[(j['a'][i]+j['b'][i])*.5*(1-1j*j['l'])]*len(j['f']) for i,name in enumerate(('eps','mu'))}
        goal.update(w_eps=.65,w_mu=.35,freqs=j["f"])
    else:goal=None
    perf=dict(angles=j.get('angles',[0.]),wave_pol=pol,metric_key=metric,direction='at_least' if 'absorption' in metric else 'at_most',target=target,unit='%' if 'absorption' in metric else 'dB')
    req=ds.MixSearchRequest(c.UncertaintyConfig(enabled,j.get('tol',0)*100.,0.,0.),comps,j['f'],c.normalize_mix_rule('linear'),prop,not prop,goal,j['d'],None if prop else perf,mode,413908,[x[0] for x in bounds],[x[1] for x in bounds],n,k,refine)
    def mat(name):
        e,m=j[str(name)]
        return c.MaterialTable([1.,20.],[e*(1-1j*j['l'])]*2,[m*(1-1j*j['l'])]*2)
    tested=[]
    original=solver.combine_mix
    def record(*args,**kwargs):
        tested.append(args[3][0])
        return original(*args,**kwargs)
    solver.combine_mix=record
    try:out=solver.run_mix_search(req,read_table=mat)
    finally:solver.combine_mix=original
    for row in out[0]:
        assert abs(sum(row.fractions)-1)<1e-10
        assert all(x[0]-1e-10<=v<=x[1]+1e-10 for v,x in zip(row.fractions,bounds))
    return out[0],tested
def robust():
    result=[]
    for i,j in enumerate(D['robust']):
        ref=sorted(j['results'],key=lambda x:x['peak'])
        target=round(.5*(ref[0]['upper']+ref[1]['lower']))
        for k in [1,2,3]:
            rows,samples=study(j,k,target=target)
            pairs=[(r.fractions[0],r.worst_mean_db+target) for r in rows]
            assert len(rows)==k
            assert all(abs(a-b)<1e-8 for a,b in zip(samples[:3],[.5,0,1])),samples
            print('robust',i,target,k,ref[0]['x'],pairs,samples[:3],flush=True)
            for rank,(x,r) in enumerate(pairs,1):
                exp=min(ref,key=lambda rec:abs(rec['x']-x))
                result.append([i,target,k,rank,x,r,exp['lower'],exp['upper'],ref[0]['x'],ref[0]['lower'],ref[0]['upper']])
    with open('out/optmix_results.csv','w') as f:
        w=csv.writer(f); w.writerow('case,target,keep,rank,x,reported,lo,hi,expected_winner,best_lo,best_hi'.split(','));w.writerows(result)
if __name__=='__main__':robust()
