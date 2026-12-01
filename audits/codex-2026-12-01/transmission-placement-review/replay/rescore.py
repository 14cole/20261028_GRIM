"""Reconstruct published claims from each retained complex field and fresh-process receipt."""
import argparse,json
from pathlib import Path
import numpy as np
POLS=('TE','TM')
ANG=np.arange(0.,360.,2.)
def readj(p):
    return json.loads(p.read_text())
def field(p,prefix=''):
    with np.load(p if p.name.endswith('.npz') else str(p)+'.npz') as z:
        if 'angles' in z:np.testing.assert_array_equal(z['angles'],ANG)
        val={s:z[prefix+s] for s in POLS}
    assert all(a.shape==(180,) and np.iscomplexobj(a) and np.isfinite(a).all() for a in val.values()),p
    return val
def err(candidate,ref):
    return {s:float(abs(candidate[s]-ref[s]).max()/abs(ref[s]).max()) for s in POLS}
def comparisons(directory,reference,entries):
    return {label:err(field(directory/key),field(directory/reference)) for label,key in entries.items()}
def run(src):
    a,b,c=(src/'results'/x for x in ('a','b','cxj'))
    A1=comparisons(a,'a1_refn',{'ny66':'a1_n66','p3_68':'a1_g68','auto95':'a1_s95','ref_g8':'a1_refg8'})
    A1['pair_n66_g68']=err(field(a/'a1_n66'),field(a/'a1_g68'));A1['pair_n66_s95']=err(field(a/'a1_n66'),field(a/'a1_s95'))
    A1['pair_n66_n88']=err(field(a/'a1_n66'),field(a/'a1_n88'));A1['pair_g34_g68']=err(field(a/'a1_g34'),field(a/'a1_g68'))
    assert A1['pair_n66_g68']['TE']<.00011<.001<min(A1[k]['TE'] for k in ('ny66','p3_68'))
    A2={}
    for off in ['0','0.001']:
        keys=['def_8_8','def_10_10','rand_10_10','refg']
        A2[off]=comparisons(a,f'a2_rand_12_12_{off}',{k:'a2_'+k+'_'+off for k in keys})
        A2[off]['pair_default']=err(field(a/f'a2_def_8_8_{off}'),field(a/f'a2_def_10_10_{off}'))
        A2[off]['default_points']={k:{j:readj(a/('a2_'+k+'_'+off+'.json'))[j] for j in ('extinction','probe_mode_max','probes')} for k in keys[:2]}
    A2['U']=readj(a/'a2_u.json')
    A3={}
    for g in ['0.06','0.3']:
        nm=lambda s:f'a3_{g}_{s}'
        A3[g]=comparisons(a,nm('refn'),{k:nm(k) for k in ['q32','q64','proj','projgrade','refg8']})
        A3[g]['quad_change']=err(field(a/nm('q32')),field(a/nm('q64')))
        A3[g]['unknowns']={k:readj(a/(nm(k)+'.json')).get('unknowns') for k in ['q32','q64','proj','projgrade']}
    B={};counts={}
    for case in ['held_3','oblique_3','oblique_star','oblique_near','oblique_off','tri_3']:
        ref=field(b/('ref_'+case+'_g8')); recs={}
        for method,target in [(m,t) for m in ['auto','ladder'] for t in ['1e-3','1e-4']]+[('auto','standard'),('ref','g5'),('ref','g8'),('top',None)]:
            key=(f'{method}_{case}_'+target) if target else f'top_{case}'
            prefix=b/key
            if not prefix.with_suffix('.json').exists():continue
            spec=readj(prefix.with_suffix('.json'));receipt=readj(b/(key+'.tree.json'))
            assert receipt['exit']==0
            rec=dict(wall_s=receipt['wall_s'],rss_mib=receipt['tree_peak_mib'],published=spec['published'])
            if 'guard' in spec:rec['guard']=spec['guard']
            if spec['published']:
                vals=field(prefix)
                rec['err']=err(vals,ref)
                if target in ('1e-3','1e-4'):
                    outcome='wrong' if max(rec['err'].values())>float(target) else 'correct'
                else:outcome='returned'
            else:
                rec['why']=spec['refusal'];outcome='refused'
            if method=='ladder':
                seq=[field(prefix,'L'+str(i)+'_') for i in range(len(spec['levels']))]
                changes=[err(x,y) for x,y in zip(seq,seq[1:])]
                accept=next((i+1 for i,delta in enumerate(changes) if max(delta.values())<=float(target)/2),None)
                assert (accept is not None)==spec['published']
                if seq:assert rec['guard']>=.01
                if accept is not None:
                    assert all(np.array_equal(vals[p],seq[accept][p]) for p in POLS)
                rec['pair_changes']=changes
            counts.setdefault(f'{method}/{target}',{}).setdefault(outcome,0)
            counts[f'{method}/{target}'][outcome]+=1
            recs[f'{method}/{target}']=rec
        if 'auto/1e-3' in recs and recs['ladder/1e-3']['published']:
            recs['ladder_over_auto_1e-3']={q:recs['ladder/1e-3'][q]/recs['auto/1e-3'][q] for q in ('wall_s','rss_mib')}
        B[case]=recs
    detuned={}
    for key in ('near','star'):
        tag=f'ladder_oblique_{key}_unguarded';data=readj(b/(tag+'.json'))
        ref=field(b/('ref_oblique_'+key+'_g8'))
        detuned[key]=dict(published=data['published'],guard=data['guard'],levels=[err(field(b/tag,'L'+str(i)+'_'),ref) for i in range(len(data['levels']))])
    Controls={}
    for label in ('multi','ghost'):
        def ctl(s):
            tag=('ref_tri_3_g8' if label=='ghost' and s=='real' else f'ctl_{label}_{s}')
            return field(b/tag)
        Controls[label]=dict(reversed=err(ctl('reversed'),ctl('real')),equal_seam=err(ctl('same12'),ctl('noseam')),air_absolute={p:float(abs(ctl('air')[p]).max()) for p in POLS})
    peak={p:float(abs(field(b/'ref_tri_3_g8')[p]).max()) for p in POLS}
    for value in Controls.values():value['air_over_nonzero_contrast_peak']={p:value['air_absolute'][p]/peak[p] for p in POLS}
    ref=field(b/'cxj_top')
    native={p.stem:err(field(p),ref) for p in sorted(c.glob('contrast-*.npz'))}
    native.update(native_seam=err(field(c/'equal-p3-um1100-d6'),field(c/'plain-p3-um1100-d6')),
                  native_reversal=err(field(c/'reverse-p3-um1800-d6'),field(c/'contrast-p3-um1800-d6')),
                  native_p2vs3=err(field(c/'contrast-p2-um1100-d6'),field(c/'contrast-p3-um1100-d6')))
    return dict(A1=A1,A2=A2,A3=A3,B=B,counts=counts,unguarded=detuned,tri_controls=Controls,true_contrast=native)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('survey',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();result=run(a.survey)
    a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result['counts'])
