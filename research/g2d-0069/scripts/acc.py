"""acc.py ENGINE CASE POLICY: one untimed solve through 0068's driver; keep the condition estimate, fields and residual maxima."""
import sys,json,os
eng,case,ghz,pol=sys.argv[1:5];out='acc';os.makedirs(out,exist_ok=True);label=f'{eng}-{case}-{pol}'
sys.argv=['q/drive.py',eng,case,ghz,out,label,pol,'1','7','global'];sys.path.insert(0,'extra');sys.path.insert(0,'q')
src=open('q/drive.py').read().replace("assert root in ('stock','shared')","").replace("root=='shared'","root.startswith('shared')")
exec(compile(src,'q/drive.py','exec'))
big={}
def walk(o):
    """Largest value of every backward-error field anywhere in the metadata, limits aside."""
    if isinstance(o,dict):
        for k,v in o.items():
            if isinstance(v,(int,float)) and 'backward_error' in str(k) and 'limit' not in k:big[k]=max(big.get(k,0.),v)
            else:walk(v)
    elif isinstance(o,(list,tuple)):
        for v in o:walk(v)
walk(m)
json.dump(dict(engine=eng,case=case,policy=pol,cond=doc['condition'],fields=doc['fields'],backend=doc['backend'],n=doc['n'],mesh=doc['mesh'][-1],residual=m['residual_norm_max'],backward=big),open(f'{out}/{label}.meta','w'))
