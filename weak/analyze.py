"""Create plot and per-channel evidence directly from stored outputs."""
import csv,json,pathlib
import numpy as np
from reference import ANGLES
from matplotlib import pyplot as plt
CASES = json.load(open("cases.json"))
def db(x):
    return 20*np.log10(np.maximum(1e-300,x))
def analyze(limit=200):
    records = []
    rows = []
    refused = []
    for case in CASES:
        i = case['id']
        if i>=limit: break
        f = pathlib.Path('out/%03d.npz'%i)
        if not f.exists(): continue
        d = np.load(f)
        if 'refused' in d:
            refused.append([i,case['family'],case['n'],str(d['refused'])])
            continue
        for r,pol in enumerate(('VV','HH')):
            exact = abs(d['hi'][r])
            low = abs(d['lo'][r])
            ghost = d['ghost'][r]
            peak = np.max(exact)
            depth = db(peak)-db(exact)
            err = db(ghost)-db(exact)
            delta = abs(d['lo'][r]-d['hi'][r])
            match = abs(db(low)-db(exact))
            good = (delta<=.005*exact)&(match<=.1)
            disk = case['family']=='disk'
            if disk and r==0: good[180]=False
            est = d['estimate'][r]
            if not np.isfinite(est): est = 2*d['change'][r]
            suggested = db((1-10**(-3/20))/est)
            covered = db(np.max(ghost))-db(ghost) <= suggested
            pct = 100*abs(ghost-exact)/peak
            faulty = ghost + .005*peak*(depth>30)
            caught = (abs(db(faulty)-db(exact))>3)&(abs(err)<=3)
            w = np.argmax(np.where(good,abs(err),-1))
            rows.append(dict(id=i, family=case['family'], n=case['n'], pol=pol,
                        retained=int(good.sum()),refinement_pct=max(delta)/peak*100,
                        suggested_db=suggested, estimated_pct=est*100,
                        worst_angle_deg=ANGLES[w] if good.any() else '',
                        worst_signed_db=err[w] if good.any() else '',
                        depth_db=depth[w] if good.any() else '',
                        magnitude_error_pct=pct[w] if good.any() else '',
                        largest_magnitude_error_pct=max(pct[good],default='')))
            for j in np.where(good)[0]:
                records.append((i,int(disk),case['n'],r,ANGLES[j],depth[j],err[j],pct[j],covered[j],caught[j],match[j],suggested))
    with open('channels.csv','w') as f:
        wr = csv.DictWriter(f,list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    with open('refused.csv','w') as f:
        csv.writer(f).writerows([['id','family','N','reason'],*refused])
    return np.array(records),rows,refused

def report(records,rows,refused):
    i,disk,n,pol,t,d,e,p,c,m,q,s = records.T
    fail = abs(e)>3
    print('certified',len(rows)//2,'refused',len(refused),'represented',len(set(i)))
    print('retained',len(i),'of',361*len(rows),'excluded',361*len(rows)-len(i),
        'including exact nulls',sum(row['family']=='disk' and row['pol']=='VV' for row in rows))
    print('max retained reference change dB',max(q),'new faults caught',int(m.sum()))
    assert m.sum()>0
    print('suggested depth p0/50/100',np.percentile([row['suggested_db'] for row in rows],[0,50,100]))
    print('covered points',int(c.sum()),'failures inside',int((fail*c).sum()))
    print('worst row columns: id disk N HH angle depth_dB signed_dB percent_peak covered fault reference_change estimated_depth')
    for key,mask in [('all',i>=0),('disk',disk==1),('polygon',disk==0),('N=0',n==0),('N=-6',n==-6)]:
        print(key,'cases',len(set(i[mask])),'points',int(mask.sum()),'failures',sum(mask&fail))
        if not mask.any():continue
        print('worst',records[np.argmax(np.where(mask,abs(e),-1))])
        print('peak percentage worst',records[np.argmax(np.where(mask,p,-1))])
        if (mask&fail).any(): print('first',records[np.argmin(np.where(mask&fail,d,np.inf))])
        for l in range(0,int(max(d[mask]))+1,10):
            idx = mask&(d>=l)&(d<l+10)
            if idx.any():
                print(l,'dB',idx.sum(),'points',len(set(i[idx])),'bodies',
                      'max |dB| %.6g'%max(abs(e[idx])),'failures',sum(idx&fail))
    bad = np.unique(i[fail]).astype(int)
    print('recheck cases',bad.tolist())
    return bad

def plot(records):
    i,disk,n,pol,t,d,e,p,c,m,q,s = records.T
    targeted = [json.loads(line) for line in open('nulls.jsonl')]
    targeted = [x['worst'] for x in targeted if x['n']==0 and x['units']=='meters']
    fig,ax = plt.subplots(2,2,figsize=(10.5,7),sharey=True,sharex=True,layout='constrained')
    for r in range(2):
        for j in range(2):
            a = ax[r,j]
            a.set_title(('2D polygons','Round disks')[r]+'  ·  '+('VV','HH')[j],loc='left',fontsize=12)
            for count,col in [(-6,'#bb480d'),(0,'#06568c')]:
                keep=(disk==r)&(pol==j)&(n==count)
                a.scatter(d[keep],np.maximum(abs(e[keep]),1e-6),s=3,color=col,alpha=.5,
                    linewidths=0,label='N = %d'%count,rasterized=True)
            if r==j==1:
                a.scatter([x['depth'] for x in targeted],[abs(x['error_db']) for x in targeted],
                        color='#831548',marker='*',s=75,label='Targeted default worst',zorder=5)
                a.text(.97,.12, '★  Worst HH error per targeted disk, N = 0',
                       transform=a.transAxes,color='#831548',ha='right',fontsize=8)
            a.axhline(3,ls='--',color='#a00c36',lw=1.3)
            a.axvline(30,ls=':',color='#53575c',lw=1.1)
            a.set_yscale('log')
            a.set_xlim(0,max(100,np.max(d)+1))
            a.set_ylim(8e-7,max(65,1.5*np.max(abs(e))))
            a.grid(True,which='major',alpha=.16)
            if j==0:a.set_ylabel('Absolute error (dB)')
            if r==1:a.set_xlabel('dB below reference peak')
            if r==0 and j==1:a.legend(loc='center right',markerscale=3,ncols=1,frameon=False)
    fig.suptitle('Certified PEC patterns at 1 GHz   ·   %d random bodies   ·   %s retained samples\n'%(len(set(i)),format(len(d),','))+
                'Dashed line marks 3 dB. Dotted line marks 30 dB below peak. Errors below 0.000001 dB are clipped.',fontsize=12)
    fig.savefig('error.png',dpi=175)
if __name__=='__main__':
    import sys
    records,rows,refused=analyze(*map(int,sys.argv[1:]))
    report(records,rows,refused)
    plot(records)
