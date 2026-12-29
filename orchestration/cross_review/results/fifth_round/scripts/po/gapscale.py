"""gapscale.py TREE GHZ: 1/8 in gap all around a rocket 8 in wide, 48 in long, 30 in behind the tip, at eight scales s (sizes x s, frequency / s); level less 20 log s must stay; exact once"""
from shapes17 import *
g=float(sys.argv[2]); d=float(sys.argv[3]); kind=sys.argv[4]; Rb,Lz=4.,48.; asp=np.array([0,1.,2,3,5,7,10,15,20]); 
gap=[(Rb,-30.),(Rb-d,-30.),(Rb-d,-30.-2*d),(Rb,-30.-2*d)] if kind=='gap' else [(Rb,-30.),(Rb+d,-30.)]
end=Rb if kind=='gap' else Rb+d
line=ogive(Rb,4*Rb,24)+gap+[(end,-Lz),(0.,-Lz)]
ex=exact3(line,g,asp); t=turned(line,72); print(f'{kind} {d} in = {d*g/11.80285:.3f} wl at {g} GHz; aspect   ',row(asp)); print('exact HH',row(ex[:,1]),'  VV',row(ex[:,0]))
L=looks3(asp,.02); o=lev(t,L,g,False)[:,0]-ex; print('before HH',drow(o[:,1]),'  VV',drow(o[:,0]))
for i in range(8):
    s=2**(i/16); w=lev(t*s,L,g/s)[:,0]-20*math.log10(s)-ex; print(f's {s:.3f} HH',drow(w[:,1]),'  VV',drow(w[:,0]),flush=True)
