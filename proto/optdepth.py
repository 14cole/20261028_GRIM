"""Compare each panel and both whole-stack winners to the independent calculations."""
from pathlib import Path
import json,sys
import numpy as np
sys.path.insert(0,'src/tools/FREDDY')
from ibc import compute as c,thickness_envelopes as th
print(c.__file__,flush=True)
assert Path(c.__file__).resolve().is_relative_to(Path('src').resolve())
def run(j,engine=th):
    layers=[];configs=[];k=0
    for lay in j['layers']:
        if 'sheet' in lay:
            layers.append(c.LoadedLayer(0,False,0,None,None,True,lay['sheet']))
            configs.append(c.LayerConfig(0,False,'','',0,True,lay['sheet']))
        else:
            t=j['nominal'][k]
            lo,hi,st=j['ranges'][k];k+=1
            e,m=complex(*lay['eps']),complex(*lay['mu'])
            layers.append(c.LoadedLayer(.0254*t,False,0,c.ConstantMaterial(e,m),None))
            configs.append(c.LayerConfig(t,False,'','',0,inv_t_min_in=lo,inv_t_max_in=hi,inv_t_accuracy_in=st,
                material_source='constant',constant_eps_real=e.real,constant_eps_imag=e.imag,constant_mu_real=m.real,constant_mu_imag=m.imag))
    f,a=j['GHz'],j['angle_deg']
    cfg=dict(f_start=str(f[0]),f_stop=str(f[-1]),f_step=str(round(f[1]-f[0],8)),a_start=str(a[0]),a_stop=str(a[-1]),
             a_step=str(a[1]-a[0]),polarization='Both' if len(j['pol'])>1 else j['pol'][0].upper(),target=str(j['target_dB']))
    return engine.run_thickness_envelopes(layers,configs,cfg)
jobs=json.load(open('cases/optdepth.json'))
import importlib.util,tempfile,csv

def check(j,engine=th):
    r=run(j,engine)
    assert [s.lower() for s in r['polarizations']]==j['pol']
    assert np.allclose(r['frequencies_ghz'],j['GHz']) and np.allclose(r['angles_deg'],j['angle_deg'])
    assert len(r['panels'])==len(j['panels'])
    err=0
    for p,q in zip(r['panels'],j['panels']):
        assert p['cases']==len(q['all']) and p['passing_cases']==q['passes']
        for key,ext,name,field in [('best','minimum','min','low'),('worst','maximum','max','high')]:
            pick=p[key+'_stack']
            assert [v for v in pick['thicknesses_in'] if v]!=[], 'no layers'
            assert np.allclose([v for v in pick['thicknesses_in'] if v],q[ext],rtol=0,atol=1e-13), (j['name'],p['label'],pick['thicknesses_in'],q[ext])
            assert np.allclose(q['all'][pick['case_index']]['d'],q[ext],rtol=0,atol=1e-13)
            err=max(err,abs(pick['worst_reflection_db']-q[key]),np.max(abs(p[name+'_db']-q[field])))
    assert err<1e-6,err
    return r,err

def export(j,r):
    paths=th.export_envelope_files(Path('out')/('optdepth_'+j['name']+'.csv'),r)
    rows=0;labels={p['label']:k for k,p in enumerate(r['panels'])}
    for path in paths:
        with open(path,encoding='utf-8-sig') as f:
            for x in csv.DictReader(f):
                p=labels[x['case']]
                row=j['panels'][p]
                pi=j['pol'].index(x['polarization'].lower())
                ai=j['angle_deg'].index(float(x['incidence_deg']))
                fi=int(np.argmin(abs(np.array(j['GHz'])-float(x['frequency_ghz']))))
                assert abs(j['GHz'][fi]-float(x['frequency_ghz']))<1e-8
                for name,field in [('minimum','low'),('maximum','high')]:
                    idx=int(x[name+'_case_index_0based'])
                    d=[t for t in json.loads(x[name+'_stack_thicknesses_in']) if t]
                    assert np.allclose(row['all'][idx]['d'],d,rtol=0,atol=1e-13)
                    assert abs(row[field][pi][ai][fi]-float(x[name+'_reflection_db']))<1e-6
                rows+=1
    assert rows==len(j['panels'])*len(j['pol'])*len(j['GHz'])*len(j['angle_deg'])
    return rows
if __name__=='__main__':
    for j in jobs:
        r,err=check(j)
        p=r['panels'][-1]
        print(j['name'],p['cases'],p['passing_cases'],p['best_stack']['thicknesses_in'],p['best_stack']['worst_reflection_db'],p['worst_stack']['thicknesses_in'],'max error',err,'CSV rows',export(j,r))
    with tempfile.TemporaryDirectory(dir='out') as tmp:
        src=Path(th.__file__)
        import shutil
        shutil.copytree(src.parent,tmp,dirs_exist_ok=True)
        copy=Path(tmp)/src.name
        old="('best_stack',lambda a,b:a<b)"
        text=src.read_text()
        assert text.count(old)==1
        copy.write_text(text.replace(old,"('best_stack',lambda a,b:a>b)"))
        spec=importlib.util.spec_from_file_location('ibc.optdepth_bad',copy)
        bad=importlib.util.module_from_spec(spec);sys.modules[spec.name]=bad
        spec.loader.exec_module(bad)
        for j in jobs:
            try:check(j,bad)
            except AssertionError as exc:print('winner reversal detected',exc)
            else:raise AssertionError('missed reversed selection')
