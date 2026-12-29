import sys,json
from pathlib import Path
sys.path.insert(0,'src/tools/FREDDY')
import ibc.compute as c
print(c.__file__,flush=True)
assert Path(c.__file__).resolve().is_relative_to(Path('src').resolve())
from ibc import worst_case as w,uncertainty as u,robust_design as r,design_search as d
def layers(case):
    result=[]
    if case['R']:result.append(c.LoadedLayer(0,False,0,None,None,True,case['R']))
    for t,e,m,l in case['layers']:
        result.append(c.LoadedLayer(t*.0254,False,0,c.ConstantMaterial(e*(1-1j*l),m*(1-1j*l)),None))
    return result
def cfg(case):
    return c.UncertaintyConfig(True,*[x*100 for x in case['tol']])
jobs=json.loads(Path('cases/t2.json').read_text())
jobs+=json.loads(Path('cases/t2_loss.json').read_text())
jobs+=json.loads(Path('cases/t2_last.json').read_text())
from ibc.ui_options import INVERSE_SCORE_WHOLE_BAND,INVERSE_SCORE_ROBUST
import numpy as np
def configs(case):
    result=[]
    if case['R']:result.append(c.LayerConfig(0,False,'','',0,True,case['R']))
    for t,e,m,l in case['layers']:
        spec={}
        if case.get("independent") and (not case.get("last_only") or len(result)==len(case["layers"])):
            for key,x in zip(('thickness','eps_real','mu_real'),case['tol']):
                spec[key]=dict(bound=x*100)
                if l and key.endswith('_real'):spec[key.replace('_real','_imag')]=dict(bound=x*100)
        result.append(c.LayerConfig(t,False,'','',0,material_source='constant',constant_eps_real=e,constant_eps_imag=-l*e,constant_mu_real=m,constant_mu_imag=-l*m,tolerances=spec))
    return result
def verify(j):
    config=configs(j)
    cand=c.InverseCandidate(0,0,0,0,0,[x.thickness_in for x in config],['']*len(config),[x.sheet_resistance for x in config])
    unc=cfg(j) if 'independent' not in j else c.UncertaintyConfig(False,0,0,0)
    rec=r.verify_candidates(config,[cand],j['GHz'],[0.],'te',unc,-10.,dict(seed=893721),continuous=False)['candidates'][0]
    return (-10.-rec['worst_margin_db'],rec['sampled_stable'],[x['worst_reflection_db'] for x in rec['refinement_history']])
def inv(j,top=1,per=False,Rs=(335,415,40),fac=(.5,1,.25)):
    if per:j={**j,'independent':True}
    config=configs(j)
    if Rs:
        config[0].inv_rs_min,config[0].inv_rs_max,config[0].inv_rs_accuracy=Rs
    if fac:
        config[-1].inv_t_min_in,config[-1].inv_t_max_in,config[-1].inv_t_accuracy_in=[(round(config[-1].thickness_in*x,14) if x != fac[1] else round(config[-1].thickness_in*x,14)+1e-12) for x in fac]
    grid=d.DesignGrid(config)
    unc=c.UncertaintyConfig(False,0,0,0) if per else cfg(j)
    request=d.InverseSearchRequest(config,j['GHz'],[0.],'te',unc,INVERSE_SCORE_ROBUST if per else INVERSE_SCORE_WHOLE_BAND,None,grid,top,'discrete',0.,0.,-10.,dict(seed=893721))
    (cands,message,_,_),done=d.run_inverse_search(request,stop_requested=lambda:False,progress=lambda *args:None)
    assert done['next_index']==grid.total
    return [(x.sheet_resistance_ohm[0],round(x.thickness_in[-1]/config[-1].thickness_in,5),x.score_db-10.) for x in cands],message
def shared(j):
    box=w.SharedBox(j['GHz'],layers(j),cfg(j))
    return float(w.highest(w.Scattering(j['GHz'],[0.],'te',box),range(len(j['GHz'])),box.starts)[0].max())
if __name__=='__main__':
    results=[]
    if 'grid' in sys.argv:
        for j in json.loads(Path('cases/t2_grid.json').read_text()):
            if j['fac']==1 and j['R']==375.:
                print(j['n'],inv(j,9),flush=True)
        sys.exit()
    updates={x['name']:x for x in json.loads(Path('cases/t2_per.json').read_text())}
    for j in jobs:
        if len(sys.argv)>1 and not any(j['name'].startswith(x) for x in sys.argv[1:]):continue
        j.update(updates.get(j['name'],{}))
        rec=dict(name=j['name'],reference=j.get('lower',j.get('db')))
        if 'independent' not in j:
            rec['climb']=shared(j)
            rec['impedance']=float(u.impedance_envelope(j['GHz'],layers(j),'pec',cfg(j))['reflection_bounds'][1].max())
        else:
            rec['inverse']=inv(j,1,True,None,None)[0][0][-1]
        if 'shift' in j: rec['witness']=float(c.compute_metal_loss_db_many(j['GHz'],0.,layers(j),'te',thickness_scale=j['shift']*c.C0/299792458)[0])
        if j.get('last_only'):
            stack=layers(j)
            stack[-1].thickness_m*=j['root_center']
            rec['witness']=float(c.compute_metal_loss_db_many(j['GHz'],0.,stack,'te')[0])
        rec['verify'],rec['stable'],rec['history']=verify(j)
        results.append(rec)
        print(json.dumps(rec),flush=True)
