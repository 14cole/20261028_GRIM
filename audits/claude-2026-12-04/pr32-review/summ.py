import json,glob,sys
for f in sorted(glob.glob('results/m_*.json')):
    n=f[10:-5]
    if n.startswith('c_'): continue
    try: r=json.load(open(f'results/{n}.json'))
    except Exception: continue
    m=json.load(open(f))
    print('=====',n,r['outcome'],r.get('error') or '',str(r.get('message') or '')[:140],'| panels',r.get('panel_count'),'P',r.get('polynomial_degree'),'cert',r.get('mesh_convergence_certified'),'|',round(m['wall_seconds']),'s',round(m['peak_tree_rss_gib'],3),'GiB of',r['budget'])
    for s in (r.get('adaptive') or {}).get('steps',[]): print('   step P%s %s %s failed=%s retry=%s'%(s['polynomial_degree'],s['nodes'],s['backend'],[x.get('backend') for x in s['failed_backends'] or []],(s.get('dense_retry') or {}).get('status')))
    for x in r.get('dense_mesh_rejections') or []: print('   REJ',x['polynomial_degree'],x['coarsening'],x['error_type'],x['reason'][:110])
    for x in r.get('admissions') or []:
        if x['plan_storage']=='disk' or x['outcome']!='admitted': print('   adm t=%s dofs=%s new=%.3f rss=%.3f->%.3f %s %s %s'%(x['t'],x['dofs'],x['new_matrix_gib'],x['rss_before_gib'],x.get('rss_after_gib',0),x['plan_storage'],x['outcome'],x.get('reason','')[:120]))
    if '-v' in sys.argv:
        for t in r.get('trace',[]): print('   TRACE',t['t'],t['transition'],t['coarsening'],t['error'],t['reason'][:160])
