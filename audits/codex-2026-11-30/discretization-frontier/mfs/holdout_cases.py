import numpy as np
CASES = {
    'w1': (3.8, (.034,.023),4.07-.015j,1.0),
    'w2': (11.,(.038,.0089),6.8-.22j,1.05-.01j),
    'w3': (14.2,(.032,.025),5.2-.00001j,1.0),
    'w4': (8.,(.04,.005),2.8-.18j,1.21-.025j),
}
def count(case):
    f,axes,eps,mu=CASES[case]
    major,minor=axes
    ka=2*np.pi*f*1e9/299792458.*abs(np.sqrt(eps*mu))*major
    return int(16*np.ceil(max(32,16+2.5*ka,12/(.75*np.arctanh(minor/major)))/16))
