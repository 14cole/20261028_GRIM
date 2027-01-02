"""nose_radius.py CODEX_FOLDER: which noses in a mirror plane Codex's mesher takes at 3 GHz: sharp, or round with a small or larger radius."""
import pathlib,sys,runpy,numpy as np
codex=sys.argv[1]
sys.argv=['x','.','.','none'];m=runpy.run_path(str(pathlib.Path(__file__).parent/'long_round.py'),run_name='m')
sys.path.insert(0,codex)
from fullwave import solve
base=m['outline']('pointed'); tail=base[-3:]
def og(n): # finer stations
  R=.0762;L=2.1336;n0=.46;rho=(R*R+n0*n0)/2/R;t=np.linspace(0,1,n)
  return [(0,L/2)]+[(float(np.sqrt(rho**2-(n0*(1-s))**2)+R-rho),L/2-n0*s) for s in t[1:]]+tail
def ball(a): # spherical cap of radius a on the same body
  o=og(65)
  return [(0,o[0][1])]+[(a*np.sin(q),o[0][1]-a*(1-np.cos(q))) for q in np.linspace(0,np.pi/2,9)[1:]]+[(.0762,o[0][1]-.46)]+tail
cases={'ogive 17 stations':og(17),'ogive 129 stations':og(129),'round tip 5 mm':ball(.005),'round tip 15 mm':ball(.015)}
import concurrent.futures as cf
def one(a):
  (n,l),s=a
  try:d=solve(m['triangles'](l,s),[3.],[0.],[0.],plan=True,progress=None)[0];return f"{n}, {s} sides: ok {d['dof']} in {d['sectors']} sectors"
  except ValueError as e:return f"{n}, {s} sides: REFUSED {str(e)[:60]}"
with cf.ProcessPoolExecutor(3) as p:
  for r in p.map(one,[(c,s) for c in cases.items() for s in (72,)]):print(r,flush=True)
