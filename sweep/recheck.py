"""Read the original stress results and independently recheck the largest missed resonance."""
from resonance import *
def summary():
    grid=np.loadtxt(Path(__file__).with_name('stress.csv'),delimiter=',').reshape(-1,2,12)
    for half in [.1,.01,.001]:
        q=grid[grid[:,0,0]==half]
        ok=(q[:,:,5].max(axis=1)<=.25)&(q[:,:,6].max(axis=1)<=.002)
        peak=abs(q[:,:,7]).max(axis=1)
        print('half span GHz, counts, accepted, rejections over .5, worst accepted, worst all',
            half,len(ok),sum(ok),sum((~ok)&(peak>.5)),max(peak[ok]),max(peak))
    rows=np.loadtxt(Path(__file__).with_name('alias.csv'),delimiter=',')
    ok=(rows[:,4]<=.25)&(rows[:,5]<=.002)&(rows[:,-1]<.001)
    if not ok.any():return
    hit=rows[ok][np.argmax(abs(rows[ok,8]))]
    m,e,t=hit[:3]
    print('largest accepted error at',int(m),e,t)
    print(evaluate(int(m),e,t,True))
    r=hit[3]
    s=e*(1-1j*t)
    f=waves(freq,r,s,46)[:,None,:]
    v=predict(f[TRAIN])
    print('refined check',score(v[HOLD],f[HOLD]),'all points',score(v,f))
    print('index, frequency, exact magnitude VV HH, trial magnitude VV HH')
    for i in range(96,105):print(i,freq[i],abs(f[i,0]),abs(v[i,0]))
    # Check zero contrast and the conductor limits by direct modal ratios.
    x=freq*r*2.e9*np.pi/C
    n=np.arange(-40,41)[:,None]
    pec=4j*np.column_stack([np.sum((-1.)**n*j(n,x)/h(n,x),axis=0) for j,h in [(jvp,h2vp),(jv,hankel2)]])
    print('PEC relative',max(abs(pec/waves(freq,r,nmax=42)-1).ravel()),'air max',max(abs(waves(freq,r,1.,40)).ravel()))
if __name__=='__main__':summary()
