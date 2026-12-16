import json, sys, glob, os
keys = sys.argv[2:] or ['dofs','seconds','peak_mib','native','physical','equilibrated','columns_over_1e12','columns','field','rA','rH','operator_term','forward','dense_equilibrated']
for f in sorted(glob.glob(sys.argv[1])):
    d = json.load(open(f)); tag = os.path.basename(f)[:-5]
    if d.get('error'): print(tag, 'ERROR', d['error'][:150]); continue
    def fm(v):
        if isinstance(v, float): return '%.3g' % v
        if isinstance(v, list): return '[' + ','.join(fm(u) for u in v) + ']'
        return str(v)
    sw = d.get('sweep') or []
    print(tag, ' '.join('%s=%s' % (k, fm(d.get(k))) for k in keys), 'acc/fb=%s' % [(s or {}).get('accepted_batches', '-') for s in sw], [(s or {}).get('fallback_batches', '-') for s in sw], 'tight=%s' % d.get('tightened'), 'rank=%s' % d.get('max_rank'), d.get('backend'), ('W:' + d['warnings'][0][:50]) if d.get('warnings') else '')
