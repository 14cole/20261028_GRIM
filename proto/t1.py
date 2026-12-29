import sys, json
sys.path[:0]=['src/tools/FREDDY','src/tools/GHOST']
import ibc.compute as c
print(c.__file__,flush=True)
from pathlib import Path
assert Path(c.__file__).resolve().is_relative_to(Path("src").resolve())
D=json.load(open('cases/t1.json'))
def imp(name):
 t,e,u,z=D['medium'][name]
 stack=[c.LoadedLayer(t*D['lambda_m'],False,0,c.ConstantMaterial(complex(*e),complex(*u)),None)]
 Z=c.compute_stack_impedance(D['fGHz'],stack,'pec')
 return Z
if __name__=='__main__':
 for name in D['medium']: print(name,imp(name)/c.ETA0-complex(*D['medium'][name][3]))
