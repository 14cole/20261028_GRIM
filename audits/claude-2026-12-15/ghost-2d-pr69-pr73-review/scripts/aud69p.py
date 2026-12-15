"""aud63.py with an in-memory sign variant of the bounded-coating couplings (no product file is changed).
usage: aud69p.py VARIANT(flip_both|flip_outer|flip_core) <aud63.py arguments...>"""
import os, runpy, sys
variant = sys.argv.pop(1); root = sys.argv[1]; sys.path.insert(0, root)
from ghost_backend.twod.formulations import combined_regions as cr
original = cr.couplings
def patched(mesh, layout):
    if 'combined_couplings' in layout: return layout['combined_couplings']
    result = original(mesh, layout); interfaces = layout['ifaces']
    cores = [i for i, f in enumerate(interfaces) if min(f['r_m'], f['r_p']) < 0]
    for (mi, rid) in list(result):
        if layout['region_props'][rid]['has_incident']: continue
        core = mi in cores
        if variant == 'flip_both' or (variant == 'flip_core' and core) or (variant == 'flip_outer' and not core): result[mi, rid] = -result[mi, rid]
    return result
cr.couplings = patched
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'aud63.py'), run_name='__main__')
