import json,glob,sys,os
pat=sys.argv[1] if len(sys.argv)>1 else ''
for f in sorted(glob.glob('results/m_%s*.json'%pat)):
    n=f[10:-5]
    try: r=json.load(open(f'results/{n}.json'))
    except Exception: continue
    m=json.load(open(f)); mc=r.get('mesh_convergence') or {}
    print('%-18s %-9s %-22s panels=%s P%s unk=%s cert=%s change=%s cond=%s | %4.0f s %.2f GiB'%(n,r['outcome'],(r.get('error') or '')[:22],r.get('panel_count'),r.get('polynomial_degree'),r.get('linear_node_count'),r.get('mesh_convergence_certified'),('%.2e'%mc['complex_max_normalized']) if mc.get('complex_max_normalized') is not None else None,('%.3g'%r['condition_est_max']) if r.get('condition_est_max') else None,m['wall_seconds'],m['peak_tree_rss_gib']))
    if '-v' in sys.argv:
        for s in (r.get('adaptive') or {}).get('steps',[]): print('      P%s %s %s %.0fs failed=%s'%(s['polynomial_degree'],s['nodes'],s['backend'],s['seconds'] or 0,[x.get('backend') for x in s['failed_backends'] or []]))
        for t in r.get('trace',[]): print('      TRACE',t['t'],t['transition'],t['coarsening'],t['error'],t['reason'][:150])
        if r['outcome']!='published': print('      ',str(r.get('message'))[:300])
