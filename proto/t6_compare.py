"""Report finite-volume traces vs each mixture prediction. Run at review root."""
import sys,json
import numpy as np
from pathlib import Path
sys.path.insert(0,'src/tools/FREDDY')
import ibc.compute as c
print(c.__file__)
D=json.loads(Path('cases/t6.json').read_text())
f,d=D['f'],D['d']
epsilon,mu=complex(D['e']),complex(D['m'])
def compare(row,rule,solver=c):
    q=row['contrast']
    kind=row['kind']
    axes=D['axes'][kind]
    p=row['fraction']
    shape=solver.ParticleShape(kind,max(axes)/min(axes),'random')
    forms=[solver.ParticleShape(),shape]
    w=[1-p,p]
    col=lambda v:[v]*len(f)
    e,m=[col(epsilon),col(epsilon*q)],[col(mu),col(mu*np.sqrt(q))]
    table=solver.combine_mix(f,e,m,w,rule,forms)
    layer=solver.LoadedLayer(.0254*d,False,0,table,None)
    prediction=solver.compute_metal_loss_db_many(f,0,[layer],'te')
    warning=solver.mix_model_advisories(rule,w,forms)
    delta=np.asarray(prediction)-np.array(row['db'])
    return dict(rule=rule,warning=warning,err=delta.tolist(),db=np.asarray(prediction).tolist(),eps=str(table.eps_r[0]),mu=str(table.mu_r[0]))
if __name__=='__main__':
    output=[]
    for i,row in enumerate(D['samples']):
        for rule in c.MIX_RULES:
            test=compare(row,rule)
            test['sample']=i
            output.append(test)
            print(i,rule,round(max(abs(x) for x in test['err']),3),test['warning'] if i<12 else '')
    Path('out/t6_comparison.json').write_text(json.dumps(output,indent=1))
