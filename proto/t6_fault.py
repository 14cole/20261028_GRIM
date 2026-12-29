from t6_compare import *
import importlib.util
row=json.loads(Path('cases/t6_limit.json').read_text())
row['db']=[row['db']]*len(f)
src=Path(c.__file__).read_text()
old='eps_r=eps_out, mu_r=mu_out'
assert src.count(old)==1
dst=Path('out/t6_mutant.py')
dst.write_text(src.replace(old,'eps_r=[5*x for x in eps_out], mu_r=mu_out'))
spec=importlib.util.spec_from_file_location('ibc.t6_mutant',dst)
bad=sys.modules['ibc.t6_mutant']=importlib.util.module_from_spec(spec)
spec.loader.exec_module(bad)
print('fault',dst)
for solver in (c,bad):
    for rule in c.MIX_RULES:
        data=compare(row,rule,solver)
        e=abs(data['err'][f.index(row['f'])])
        print(rule,e)
        assert (e>1e-6)==(solver is bad)
