"""Gamma-product check on the infinite impedance wedge with edge-normal incidence."""
import csv
import numpy as np
from scipy.special import loggamma

from exact import material
from spheres import HERE, FREQ, COATS
from GRIM_Backend.po.calculation import coated_skin as grim


def product(t, beta, s):
    # Return log of four Maliuzhinets functions up to a w-independent constant.
    # Pair consecutive terms from the cosh expansion, sum each pair over m
    # with the Weierstrass gamma product. No quadrature or strip continuation.
    idx=np.array([16,32,64,128,256])
    a=.25+(np.arange(idx[-1])+.5)*(beta/np.pi)
    b=a+.5
    v=np.arcsin(s)
    row=0
    for sign in [-1,1]:
        shift=(beta/2+sign*(np.pi/2-v))
        for y in [shift,-shift]:
            u=(t+y)[:,None]/(2*np.pi)
            row += (loggamma(b+u)+loggamma(b-u)
                    -loggamma(a+u)-loggamma(a-u)).cumsum(axis=1)[:,idx-1]
    return row


def reference(beta,obs,s):
    t=obs-beta/2
    nu=np.pi/beta
    base=product(t,beta,s)
    def term(a):
        ratio=np.exp(product(a,beta,s)-base)
        # Extrapolate in reciprocal truncation length. Compare adjacent estimates.
        for power in range(1,4):
            ratio=(2**power*ratio[:,1:]-ratio[:,:-1])/(2**power-1)
        pole=nu*np.cos(nu*t)/(np.sin(nu*a)-np.sin(nu*t))
        return ratio*pole[:,None]
    return (term(t-np.pi)-term(t+np.pi)).T


def generate():
    rows=[]
    for degrees in [225,270,315]:
        beta=np.deg2rad(degrees)
        obs=np.deg2rad(np.arange(.5,degrees,2.))
        for coat in COATS:
            z=np.array([material(coat,f)[2] for f in FREQ])
            table=grim.CoatedEdges([beta],np.stack([z,z]))
            correction=table.correction(np.full_like(obs,beta),obs)
            direct,first,_,second,_=grim._edge_parts(beta,obs)
            r1=grim.reflection(z,np.abs(np.sin(obs))[:,None])
            r2=grim.reflection(z,np.abs(np.sin(beta-obs))[:,None])
            for k,pol in enumerate(('VV','HH')):
                add=first[:,None]*r1[k]+second[:,None]*r2[k]
                sampled=direct+(-1)**k*add+correction[:,:,k]
                sine=1/z if k==0 else z
                integral=grim.wedge_diffraction(beta,obs,sine)
                for j,f in enumerate(FREQ):
                    coarse,exact=reference(beta,obs,sine[j])
                    db=lambda q:20*np.log10(abs(q))
                    for i,az in enumerate(np.rad2deg(obs)):
                        rows.append(dict(material=coat,GHz=f,exterior_deg=degrees,az_deg=az,
                            el_deg=0,pol=pol,reference_dB=db(exact[i]),
                            integral_dB=db(integral[i,j]),table_dB=db(sampled[i,j]),
                            depth=max(0.,db(exact).max()-db(exact[i])),
                            reference_change_dB=abs(db(exact[i])-db(coarse[i])),
                            diff_integral_dB=db(integral[i,j])-db(exact[i]),
                            diff_table_dB=db(sampled[i,j])-db(exact[i]),
                            integral_abs=abs(integral[i,j]-exact[i]),
                            table_abs=abs(sampled[i,j]-exact[i])))
            print(coat,degrees,flush=True)
    with (HERE/'wedges.csv').open('w',newline='') as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    return rows


if __name__=='__main__':
    generate()
