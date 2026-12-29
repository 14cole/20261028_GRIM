from compare import *
from ghost_backend.execution.options import automatic_options
for name,items in models.items():
    for fn,pre,kw in [(cert,'auto',dict(execution_options=automatic_options())),(bc,'fixed',{})]:
        tag=pre+name
        r=run(tag,geo(items),fn,**kw)
        if r:
            m=r['metadata']
            print(m.get('mesh_convergence_certified'),m.get('panel_count'),m.get('polynomial_degree'),m.get('factorization'),m.get('segment_count'))
            report(tag,name,'b' if fn==bc else 'm')
