"""Does the corner cycle track the independently integrated root contacts?"""
from metrics import *

def agreement(folder,make):
    rows=[]
    for c in 'AB':
        with np.load(HERE17/(c+'.npz')) as h,np.load(folder/'cycle'/(c+'.npz')) as a,\
                np.load(folder/'local'/(c+'.npz')) as r:
            for k in METHODS:
                x,y,z=[v[k+'_amp'] for v in (h,a,r)]
                f,g,j=[v[k+'_root'] for v in (h,a,r)]
                d=observed(y,z)
                d['case']=c
                d['method']=k
                d['higher_dBsm']=db(x).ravel()
                d['higher_dB']=d.higher_dBsm-d.ref_dBsm
                d['higher_um']=1.e6*abs(x-z).ravel()
                d['cycle_um']=1.e6*abs(y-z).ravel()
                d['higher_root']=repeat(relative(f,j))
                d['cycle_root']=repeat(relative(g,j))
                d['level_closer']=d.abs_dB<d.higher_dB.abs()
                d['complex_closer']=d.cycle_um<d.higher_um
                d['root_closer']=d.cycle_root<d.higher_root
                rows.append(d)
    d=pd.concat(rows,ignore_index=True)
    save(folder,'agreement.csv.gz',d,make)
    def rms(v):return np.sqrt(np.mean(v*v))
    g=d.groupby(['case','method'],sort=False).agg(n=('case','size'),
        levels=('level_closer','sum'),amplitudes=('complex_closer','sum'),roots=('root_closer','sum'),
        higher_um=('higher_um',rms),cycle_um=('cycle_um',rms),
        higher_root=('higher_root',rms),cycle_root=('cycle_root',rms),
        higher_max=('higher_dB',lambda v:v.abs().max()),cycle_max=('abs_dB','max'))
    save(folder,'agreement.csv',g.reset_index(),make)
    print('Compared both corner choices with independent junction values for',len(d),'samples.')
