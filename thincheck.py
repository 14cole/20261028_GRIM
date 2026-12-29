from compare import *
from ghost_backend.execution.options import execution_scope
for n in [-20,-40,-64,-80,-120,-150,-159,-160,-161,-200,-300,-400,-600,-800]:
    for fn in [mono,cert] if n in [-120,-160,-200,-300] else [mono]:
        tag=f'film{fn.__name__}{n}'
        r=run(tag,geo(strip,n),fn)
        if r:
            a=field(r,'VV')
            b=ref('thin',1,'m')
            print(r['metadata']['panel_count'],a[0],max(abs(a-b))/max(abs(b)),max(abs(a/b-1)))
