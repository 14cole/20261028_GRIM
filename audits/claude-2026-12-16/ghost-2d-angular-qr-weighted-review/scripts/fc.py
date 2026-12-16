import json, glob, sys, os
for f in sorted(glob.glob(sys.argv[1])):
    d = json.load(open(f)); fc = d.get('forecast') or []
    if d.get('error') or not fc or not fc[0]: continue
    print('%-22s n=%-6s' % (os.path.basename(f)[:-5], d['dofs']), ' | '.join('op %.2f inv %.2f build %.2f (inv %.0f MiB of %.0f)' % (o['storage_ratios'][0], o['storage_ratios'][1],
        (o.get('construction_comparison') or {}).get('accounted_to_forecast_ratio', float('nan')), o['inverse_actual_bytes']/2**20, o['inverse_forecast_bytes']/2**20) for o in fc if o))
