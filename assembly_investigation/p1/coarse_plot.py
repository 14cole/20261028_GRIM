"""Plot full-cluster truncation errors after coarse.py. Requires Matplotlib."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

rows = np.genfromtxt('coarse_looks.csv', delimiter=',', names=True, dtype=None, encoding='utf-8')
fig,axes=plt.subplots(4,3,figsize=(14,9),sharex=True,sharey=True,layout='constrained')
for i,(z,p) in enumerate([('PEC','VV'),('PEC','HH'),('Z0.35','VV'),('Z0.35','HH')]):
    for j,f in enumerate([.75,1.5,2.25]):
        ax=axes[i,j]
        subset=rows[(rows['Z']==z)&(rows['pol']==p)&(rows['GHz']==f)]
        ax.axhspan(-3,3,color='#cee9dc',alpha=.85)
        for order,c in [(4,'#b45309'),(6,'#007699'),(8,'#31305d')]:
            data=subset[subset['body_order']==order]
            ax.plot(data['az_deg'],data['error_dB'],color=c,lw=.95,label=f'{order}/{order-2}')
        ax.set_xticks([0,90,180,270,360])
        ax.set_xlim(0,360)
        ax.set_yscale('symlog',linthresh=3)
        ax.set_yticks([-30,-10,-3,0,3,10,30],labels=['−30','−10','−3','0','3','10','30'])
        ax.grid(alpha=.18)
        if i==0:ax.set_title(f'{f:g} GHz')
        if j==0:ax.set_ylabel(f'{z}  {p}   (dB)')
        if i==3:ax.set_xlabel('Azimuth (degrees)')
axes[0,0].legend(ncols=3,loc='upper right',fontsize=8,frameon=False)
fig.suptitle('Whole cluster, coarse minus fine   •   body/pod order   •   green band ±3 dB, logarithmic outside')
fig.savefig('coarse.png',dpi=140)
