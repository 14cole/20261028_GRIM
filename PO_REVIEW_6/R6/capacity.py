"""Count arrays for the R7 mesh family without filling dense matrices."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R7'))
import long
long.configure()
import sectors as s
g=long.g

def counts(n):
    t,ed,(a,b,upper,center,width),N=s.band('full',n,1,False,False)
    x=g.profile(n)
    m=(x[:,1]>a-1e-10).sum()+(x[:,1]<b+1e-10).sum()-2
    pos,_=s.source(t,ed,N,s.fw.q7)
    e=np.linalg.norm(t-np.roll(t,1,axis=1),axis=2)
    return dict(n=n,triangles=len(t),count=N,meridian=m,unique=len(pos[0]),max_mm=1e3*e.max(),
                median_mm=1e3*np.median(e),axial_mm=50.8/n)

def plan(n,triangles,count,meridian,unique,max_mm,median_mm,axial_mm,f,M):
    N,m,q=count,meridian,unique
    # Full triangle fill, four equal sector matrices, and both signed mode cross blocks.
    table=16*5*m*q*(M+2)
    dense=16*N*N
    sectors=dense//4
    drive=16*N*432
    scratch=16*(12*(2*m+4)**2+6*(2*m+4)*(N//4)+4*(2*m+4)*432+6*5*m*q)
    lower=max(dense,table+sectors+drive)
    allowance=max(3*dense+2*drive,table+sectors+2*drive+scratch)+512*2**20
    return dict(GHz=f,order=M,n=n,triangles=triangles,count=N,meridian=m,unique=q,max_mm=max_mm,median_mm=median_mm,
       axial_mm=axial_mm,max_in_lambda=max_mm*f/299.792458,median_in_lambda=median_mm*f/299.792458,
       table_GB=table/1e9,one_dense_GB=dense/1e9,lower_GB=lower/1e9,planning_GB=allowance/1e9)

if __name__=='__main__':
    rows=[]
    for n in range(2,13):
        data=counts(n)
        for f,M in [(3,24),(5,24),(10,40)]:rows.append(plan(**data,f=f,M=M))
    pd.DataFrame(rows).to_csv(HERE/'capacity.csv',index=False)
