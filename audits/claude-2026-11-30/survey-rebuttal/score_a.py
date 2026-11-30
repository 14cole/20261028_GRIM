import json, os, numpy as np
R='results/a'; L=lambda t:np.load(f'{R}/{t}.npz'); J=lambda t:json.load(open(f'{R}/{t}.json'))
E=lambda a,b:{p:float(np.max(abs(a[p]-b[p]))/np.max(abs(b[p]))) for p in ('TE','TM')}
out={}
ref=L('a1_refn'); a1=dict(reference_cross_family=E(L('a1_refg8'),ref),reference_ghost_5_vs_8=E(L('a1_refg5'),L('a1_refg8')))
for t in ('n66','n88','g68','g34','s95'): a1['error_'+t]=E(L('a1_'+t),ref)
for a,b in (('n66','g68'),('n66','s95'),('n66','n88'),('g34','g68')): a1[f'pair_{a}_{b}']=E(L('a1_'+a),L('a1_'+b))
out['a1']=a1
a2={'u':{k:J('a2_u')[k] for k in ('default_points','inside_conductor','in_air')}}
for off in ('0','0.001'):
    if not os.path.exists(f'{R}/a2_refg_{off}.npz'): continue
    refn=L(f'a2_rand_12_12_{off}'); r=dict(ghz=J(f'a2_def_8_8_{off}')['ghz'],reference_rand_10_vs_12=E(L(f'a2_rand_10_10_{off}'),refn),reference_cross_family=E(L(f'a2_refg_{off}'),refn))
    for t in ('def_8_8','def_10_10'):
        j=J(f'a2_{t}_{off}'); r[t]=dict(error=E(L(f'a2_{t}_{off}'),refn),extinction=j['extinction'],probe_mode_max=j['probe_mode_max'],probes=j['probes'])
    r['default_pair_change']=E(L(f'a2_def_8_8_{off}'),L(f'a2_def_10_10_{off}')); a2[off]=r
out['a2']=a2
a3={}
for g in ('0.3','0.06'):
    if not os.path.exists(f'{R}/a3_{g}_refn.npz') or 'TE' not in L(f'a3_{g}_refn').files: continue
    ref=L(f'a3_{g}_refn'); r=dict(reference_cross_family=E(L(f'a3_{g}_refg8'),ref),reference_ghost_5_vs_8=E(L(f'a3_{g}_refg5'),L(f'a3_{g}_refg8')))
    for v in ('q32','q64','proj','projgrade'): r['error_'+v]=E(L(f'a3_{g}_{v}'),ref); r['unknowns_'+v]=J(f'a3_{g}_{v}')['unknowns']
    r['change_q32_q64']=E(L(f'a3_{g}_q32'),L(f'a3_{g}_q64')); a3[g]=r
out['a3']=a3
json.dump(out,open('results/a_score.json','w'),indent=1); print(json.dumps(out,indent=0))
