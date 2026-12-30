from check import *
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def db(z):
    return 10*np.log10(4*np.pi*abs(z)**2+1e-100)

def main(freqs):
    rows=[];counts=[];summary=[]
    for f in freqs:
        y=[db(np.load(HERE/f'{mode}_{f}.npy')) for mode in CUTS+['PO']]
        coarse,medium,ref,po=y
        u=abs(medium-ref)
        span=np.ptp(y[:3],axis=0)
        depth=ref.max(axis=0,keepdims=True)-ref
        d=po-ref
        summary.append([f,ref.size,*np.percentile(u,[50,90,100]),(u<=.5).sum(),(span<=.5).sum(),
                        (abs(d)>3).sum(),((abs(d)>3)&(span<=.5)).sum()])
        fig,ax=plt.subplots(4,2,figsize=(15,10),layout='constrained',sharex=True)
        for j,el in enumerate(EL):
            for p,pol in enumerate(['VV','HH']):
                a,b=ax[2*j,p],ax[2*j+1,p]
                a.set_title(f'{f} GHz   ·   {pol}   ·   {el}° elevation')
                for label,arr,color in zip(['7,440','10,000','14,712','PO'],y,
                                          ['#948eb5','#059883','#143352','#d45d1e']):
                    a.plot(AZ,arr[:,j,p],label=label,color=color,lw=1)
                    if arr is not ref:
                        b.plot(AZ,(arr-ref)[:,j,p],color=color,lw=1)
                if not j and not p:a.legend(ncol=4,fontsize=8)
                a.set_ylabel('Level (dBsm)')
                b.set_ylabel('Δ vs 14,712 (dB)')
                b.axhspan(-3,3,color='#8799ae',alpha=.18)
                if j:b.set_xlabel('Azimuth (degrees)')
                for x in (a,b):
                    x.grid(alpha=.18)
                    x.set_xticks(np.arange(0,361,45))
                for i,az in enumerate(AZ):
                    at=i,j,p
                    rows.append([f,az,el,pol,*[z[at] for z in y],d[at],depth[at],u[at],span[at],int(abs(d[at])>3)])
                for lo,hi in [(0,10),(10,20),(20,30),(30,40),(40,np.inf),(0,np.inf)]:
                    keep=(depth[:,j,p]>=lo)&(depth[:,j,p]<hi)
                    stable=keep&(span[:,j,p]<=.5)
                    miss=abs(d[:,j,p])>3
                    counts.append([f,el,pol,lo,hi,keep.sum(),(keep&miss).sum(),stable.sum(),(stable&miss).sum()])
        fig.savefig(HERE/f'cuts_{f}.png',dpi=135)
        plt.close(fig)
    for file,header,data in [
        ('levels','GHz az el pol EFIE7440 EFIE10000 EFIE14712 PO3664 delta_dB depth_dB last_change_dB range_dB over3',rows),
        ('summary','GHz total median_change p90_change max_change last_le0p5 range_le0p5 PO_diff_gt3 PO_diff_gt3_range_le0p5',summary),
        ('depth','GHz el pol low high total over3 range_le0p5 over3_range_le0p5',counts)]:
        with (HERE/(file+'.csv')).open('w') as g:
            w=csv.writer(g,lineterminator='\n')
            w.writerow(header.split())
            w.writerows(data)
    print(summary)
if __name__=='__main__':main(FREQ)
