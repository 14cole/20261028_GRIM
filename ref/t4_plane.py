"""Pure Python slab and PEC-normalized specular checks, positive j omega t.
Run with refenv/bin/python ref/t4_plane.py in review folder.
The layer front is z=0. At the specular direction, define complex return as
field(plate+Z)/field(identical PEC plate), so expect -Gamma_tangential
for both polarizations as aperture tends to infinity. BW=monochromatic.
"""
import cmath as cm, math, csv
from pathlib import Path

C = 299792458.
Z0 = 376.730313668
fGHz = 9.35
wav = C/(fGHz*1e9)
# d_inches, epsilon, mu. Choose electric and magnetic cases with loss.
materials = [('M',.166, 2.15-.54j, 1.31-.39j), ('E',.083, 8.91-1.13j, 1.)]

def slab(angle,pol,d,eps,mu):
    s,c = math.sin(math.radians(angle)),math.cos(math.radians(angle))
    q = cm.sqrt(eps*mu-s*s)
    zair, zslab = (1/c,mu/q) if pol=='TE' else (c,q/eps)
    phi = 2*math.pi*(d*.0254/wav)*q
    zin = 1j*zslab*cm.tan(phi)
    gamma = (zin-zair)/(zin+zair)
    # Independent geometric sum at first interface with a PEC round trip.
    r = (zslab-zair)/(zslab+zair)
    phase = cm.exp(-2j*phi)
    summed = r-(1-r*r)*phase/(1-r*phase)
    assert abs(gamma-summed) < 1.e-12
    assert abs(gamma) <= 1+1.e-12
    return zin,zair,gamma

def db(z):
    return 20*math.log10(abs(z))

def phase(z):
    return math.degrees(cm.phase(z))

def run():
    # Every integer degree to 89 for plane & PO, five-degree increments
    # to 80 for the 2D strip, broadside for BoR. Apertures 8,16,32
    # wavelength widths where solver permits. Compare PEC-normalized
    # returns, avoid dividing out a theoretical infinite-plane field.
    with Path('cases/t4.csv').open('w',newline='') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow('material fGHz d_inches eps mu angle pol zin_ohm scalar_ohm gamma gamma_ibc exact_db ibc_db error_db phase_deg ibc_phase_deg error_deg'.split())
        for key,d,eps,mu in materials:
            z0=slab(0,'TE',d,eps,mu)[0]
            for angle in range(90):
                for pol in ('TE','TM'):
                    z,za,g=slab(angle,pol,d,eps,mu)
                    gi = (z0-za)/(z0+za)
                    assert abs(slab(angle,pol,0,eps,mu)[2]+1)<1e-14
                    assert abs(slab(angle,pol,d,1,1)[2]+cm.exp(-4j*math.pi*d*.0254/wav*math.cos(math.radians(angle))))<1e-13
                    w.writerow([key,fGHz,d,eps,mu,angle,pol,z*Z0,z0*Z0,g,gi,db(g),db(gi),db(gi/g),phase(g),phase(gi),phase(gi/g)])
if __name__=='__main__':
    run()
