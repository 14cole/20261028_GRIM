"""Rectangular PEC core in an irregular lossless coating, dimensions in metres."""
import numpy as np

def loop(x):
    a=np.array(x);return np.vstack([a,a[0]])
outer=loop([[-.046,-.037],[.048,-.034],[.041,.041],[-.042,.036]])
a,b=.043,.027
inner=loop([[-a/2,-b/2],[a/2,-b/2],[a/2,b/2],[-a/2,b/2]])
chains=[(outer,1,0),(inner,-1,1)]
material={1:(3.2,1.)}

core_mode_ghz=299792458.0*.5*np.hypot(1/a,1/b)/np.sqrt(3.2)/1e9
