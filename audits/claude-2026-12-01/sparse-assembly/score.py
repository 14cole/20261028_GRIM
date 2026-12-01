import json,glob,numpy as np,os
R='results/'; J=lambda t:json.load(open(R+t+'.json')); L=lambda t:np.load(R+t+'.npz'); out={}
E=lambda a,b:{p:float(np.max(abs(a[p]-b[p]))/np.max(abs(b[p]))) for p in ('TE','TM')}
def asm(t):
    a=J(t)['assemblies'][0]; d=dict(unknowns=a['unknowns'],coefficients=a['evaluated'],panel_pairs=a['panel_pairs'],phases=a['phases'],fallback_lists=len(a.get('fallback_lists',[])),enrichments=a.get('enrichments'),
        gate=a['scaled_sampled_row_error'],lists=a['lists'],mean_rank=a['mean_rank'],far_bytes=a['far_bytes'])
    if 'exhaustive' in a: d['exhaustive']=a['exhaustive']['summary']
    return d
for case in ('mixed24','plain','shells','mixed12'):
    c={}
    for m in ('shipping','nested'):
        ts=[json.load(open(f)) for f in sorted(glob.glob(R+f'time_{case}_{m}_*.tree.json'))]; w=[t['wall_s'] for t in ts]; r=[t['tree_peak_mib'] for t in ts]
        c[m]=dict(wall_median=float(np.median(w)),wall_range=[min(w),max(w)],peak_mib_median=float(np.median(r)),**asm(f'time_{case}_{m}_1'),stage_seconds=J(f'time_{case}_{m}_1')['stage_seconds'])
    c['field_difference']=E(L(f'time_{case}_nested_1'),L(f'time_{case}_shipping_1')); out[case]=c
out['exhaustive']={t:asm(t) for t in ('b_shipping','b_nested','d1','d2','d3','e_ship','e_nest','xx_plain_shipping','xx_plain_nested','xx_shells_shipping','xx_shells_nested') if os.path.exists(R+t+'.json')}
f={}
for g in glob.glob(R+'fault_*.json'):
    j=J(os.path.basename(g)[:-5]); a=j['assemblies']; f[os.path.basename(g)[6:-5]]=dict(ok=j['ok'],refusal=j.get('refusal'),backend=j.get('backend'),assemblies=len(a),fault=a[0].get('fault'),gate=a[0].get('scaled_sampled_row_error'),residual=j.get('residual'),
        field_vs_shipping=E(L(os.path.basename(g)[:-5]),L('time_mixed12_shipping_1')) if j['ok'] else None)
out['fault']=f
ref=L('ref_p3_8'); out['reference']=dict(same_family=E(L('ref_p3_5'),ref) if J('ref_p3_5')['ok'] else J('ref_p3_5').get('refusal'),cross_family=E(L('ref_ny'),ref) if J('ref_ny')['ok'] else J('ref_ny').get('refusal'),
    shipping_error=E(L('time_mixed24_shipping_1'),ref),nested_error=E(L('time_mixed24_nested_1'),ref))
au={}
for m in ('shipping','nested'):
    j=J(f'auto_mixed24_{m}'); t=json.load(open(R+f'auto_mixed24_{m}.tree.json')); au[m]=dict(ok=j['ok'],refusal=j.get('refusal'),wall=t['wall_s'],peak_mib=t['tree_peak_mib'],backend=j.get('backend'),unknowns=j.get('unknowns'),degree=j.get('degree'),
        assemblies=[dict(n=a['unknowns'],mode=a['mode'],coef=a.get('evaluated'),fb=len(a.get('fallback_lists',[]))) for a in j['assemblies']],error=E(L(f'auto_mixed24_{m}'),ref) if j['ok'] else None)
if au['shipping']['ok'] and au['nested']['ok']: au['difference']=E(L('auto_mixed24_nested'),L('auto_mixed24_shipping'))
out['automatic']=au
json.dump(out,open(R+'score.json','w'),indent=1)
for c in ('mixed24','plain','shells','mixed12'):
    for m in ('shipping','nested'):
        d=out[c][m]; print(c,m,d['unknowns'],'wall %.1f [%.1f,%.1f]'%(d['wall_median'],*d['wall_range']),'MiB %d'%d['peak_mib_median'],'coef %.3g pairs %.3g'%(d['coefficients'],d['panel_pairs']),'fb',d['fallback_lists'],{k:(v['coefficients'],round(v['seconds'],1)) for k,v in d['phases'].items()},'asm',round(d['stage_seconds']['hmatrix_assembly'],1))
    print('  diff',out[c]['field_difference'])
for k,v in out['exhaustive'].items(): print(k,v['unknowns'],v.get('exhaustive'),'fb',v['fallback_lists'],'gate',v['gate'])
for k,v in sorted(out['fault'].items()): print(k,v)
print(out['reference']); print(json.dumps(out['automatic'])[:1500])
