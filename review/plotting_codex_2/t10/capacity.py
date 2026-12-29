"""Reproduce unambiguous area and memory estimates without allocating the fit."""
import numpy as np
from GRIM_Backend.isar.mask_operator import fit_half_extents
from GRIM_Backend.isar.backprojection import geometry,working_set_bytes
from GRIM_Backend.isar.memory import compute_memory_policy

C=299792458.
for n,m in [(721,401),(7200,2000)]:
    a = np.linspace(-15,15,n)
    f = np.linspace(8,12,m)*1e9
    # No image allocated. This allows geometry() to return axis vectors.
    with compute_memory_policy(64*2**30):
        x,y = geometry(a,f,0)[4]
    print('full image',n,m,len(x),len(y),working_set_bytes((x,y),m)/2**30,'GiB')
    theta = np.radians(a)
    half,_ = fit_half_extents(a,f,0,np.ones((n,m),bool))
    span = np.array([np.ptp(np.outer(f[[0,-1]],u)) for u in (np.sin(theta),np.cos(theta))])
    count = 1+2*np.ceil(half*3*span/C).astype(int)
    lower = 700*n*m+16*2**20
    need = lower+260*np.prod(count)
    print('fit',*count,'at least',lower/2**30,'policy estimate',need/2**30,'GiB')
    # A fully finite rectangular selection can be rejected before the
    # reconstruction request if even the sample storage estimate fails.
    assert lower <= need
    budget=6*2**30
    print('lower bound above 6 GiB',lower>budget,'full estimate above',need>budget)
    print('Hann peak dB',20*np.log10(np.average(10**((np.arange(m)%2)/20),weights=np.hanning(m))))
