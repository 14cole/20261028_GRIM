"""Score all look samples without thresholding away weak returns."""
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from spheres import HERE,RADII,COATS,AZ,FREQ


def read(stem):
    with (HERE/(stem+'.csv')).open() as stream:
        return [{k:x if k in ('pol','material') else float(x) for k,x in row.items()}
                for row in csv.DictReader(stream)]


def save(stem,rows):
    with (HERE/(stem+'.csv')).open('w',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def join():
    points=lambda r:(r['material'],r['mm'],r['GHz'])
    key=lambda r:(*points(r),r['az'],r['pol'])
    lookup={points(r):r for r in read('reference')}
    stock={key(r):r['stock'] for r in read('stock')}
    angle={key(r):r['angle'] for r in read('angle')}
    rows=[]
    for x in read('raw'):
        a=lookup[points(x)]
        y=dict(x,ibc=a['ibc'],layer=a['layer'],
               numerical_check_dB=a['numerical_check_dB'])
        for ref in ('layer','ibc'):
            peak=max(u[ref] for k,u in lookup.items() if k[:2]==points(x)[:2])
            y['depth_'+ref]=peak-a[ref]
            for model in ('po','ghost'):
                y[model+'_minus_'+ref]=x[model]-a[ref]
        y['ibc_minus_layer']=a['ibc_minus_layer']
        if x['triangles']==3968:
            assert abs(stock[key(x)]-x['po'])<1e-9
            y['angle']=angle[key(x)]
            y['angle_minus_layer']=y['angle']-a['layer']
        else:
            y['angle']=y['angle_minus_layer']=''
        rows.append(y)
    expected=len(RADII)*len(COATS)*len(AZ)*len(FREQ)*2
    assert len(rows)==2*expected and len(stock)==len(angle)==expected
    assert len({(key(v),v['triangles']) for v in rows})==2*expected
    save('levels',rows)
    return [r for r in rows if r['triangles']==3968]


def count(rows,tests):
    acc=[]
    for (name,col,depth) in tests:
        for pol in ('VV','HH'):
            for lo,hi in [(0,np.inf)]+[(j,j+10) for j in range(0,150,10)]:
                v=[r[col] for r in rows if r['pol']==pol and lo<=r[depth]<hi]
                if v:
                    a=np.abs(v)
                    acc.append(dict(test=name,pol=pol,lower_dB=lo,upper_dB=hi,
                                    n=len(a),over3=(a>3).sum(),max_abs_dB=max(a)))
    return acc


def plot(groups,name,keys,ref,labels):
    fig,axes=plt.subplots(len(groups),2,figsize=(11.5,len(groups)*2.7),squeeze=False)
    for (title,data),(left,right) in zip(groups,axes):
        x=np.array([r['az'] if 'az' in r else r['az_deg'] for r in data])
        y=np.array([r[ref] for r in data])
        left.plot(x,y,lw=2.6,label=labels[0],color='#162936')
        right.axhspan(-3,3,color='#e5f1ea')
        for key,lab,c,ls in zip(keys,labels[1:],['#c45213','#0078b5','#8360a2','#238556'],
                                ['-','--',':','-.']):
            v=np.array([r[key] for r in data])
            left.plot(x,v,ls=ls,color=c,label=lab,lw=1.6)
            right.plot(x,v-y,ls=ls,color=c,lw=1.6)
        left.set_title(title,loc='left',fontsize=10)
        left.set_ylabel('dBsm' if name=='spheres' else 'Coefficient (dB)')
        right.set_ylabel('Difference (dB)')
        right.set_title('Signed difference from '+labels[0],loc='left',fontsize=10)
        for ax in (left,right):
            ax.grid(color='#ccd7db',alpha=.5)
            ax.set_xlim(x[0],x[-1])
            ax.spines[['top','right']].set_visible(False)
    for a in axes[-1]:
        a.set_xlabel('Azimuth (degrees)')
    h,l=axes[0,0].get_legend_handles_labels()
    fig.legend(h,l,loc='upper center',ncol=len(l),frameon=False)
    fig.tight_layout(rect=(0,0,1,.948))
    fig.savefig(HERE/(name+'.png'),dpi=135)
    plt.close(fig)


if __name__=='__main__':
    fine=join()
    wedge=read('wedges')
    stats=count(fine,[(k,k,'depth_'+k.split('_')[-1]) for k in (
        'po_minus_layer','angle_minus_layer','ghost_minus_layer','ibc_minus_layer',
        'ghost_minus_ibc','po_minus_ibc')])
    stats+=count(wedge,[(k,k,'depth') for k in ('diff_integral_dB','diff_table_dB')])
    save('depth',stats)
    groups=[]
    for mm,coat,f,pol in [(8,'magnetic',1,'HH'),(25,'magnetic',3,'VV'),
                           (25,'dielectric',7,'HH'),(50,'dielectric',7,'VV')]:
        choose=[r for r in fine if (r['mm'],r['material'],r['GHz'],r['pol'])==(mm,coat,f,pol)]
        groups.append((f'{mm} mm   /   {coat}   /   {f} GHz   /   {pol}',choose))
    plot(groups,'spheres',['po','ghost','angle','ibc'],'layer',
         ['shell','PO','GHOST option','angle trial','impedance sphere'])
    groups=[]
    for beta,coat,f,pol in [(225,'dielectric',1,'VV'),(270,'magnetic',5,'VV'),
                             (270,'magnetic',5,'HH'),(315,'magnetic',10,'VV')]:
        choose=[r for r in wedge if (r['exterior_deg'],r['material'],r['GHz'],r['pol'])==(beta,coat,f,pol)]
        groups.append((f'{beta}°   /   {coat}   /   {f} GHz   /   {pol}',choose))
    plot(groups,'wedge',['table_dB','integral_dB'],'reference_dB',
         ['gamma product','GRIM table','GRIM integral'])
