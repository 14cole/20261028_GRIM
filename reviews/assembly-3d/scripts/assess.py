"""Create exact angle-by-angle audit on complex Assembly readback and independent solutions."""
import numpy as np, sys, csv, json, itertools
from examine import db,exclude
from secondary import extra
from study import read,plans,az,el,freq,predict,FINS,out,key
dest=out.parent/'results';dest.mkdir(exist_ok=True)
def load(kind):
 As=[];Refs=[]
 for j in [0,1,2]:
  if kind in ['body','singles']:d=read(j/2,kinds=FINS if kind=='body' else None)
  else:d,_,_=extra(kind,j)
  with np.load(out/f'assembly_{j}_{kind}.npz') as file:
   a=dict(file);fr=a.pop('freq');a.pop('az');a.pop('el')
  M=plans()
  for name,x in a.items():
   assert np.max(np.abs(x-predict(d,M[name])))<1.e-12
  As.append(a);Refs.append(d)
 for name in As[-1]:
  r=name.split('_',1)[1]
  A=np.stack([a[name] for a in As]);R=np.stack([d[r] for d in Refs])
  yield name,A,R,fr
def diagnostics(A,R,i):
 # codes +1 supported pass, -1 supported miss, 0 indeterminate, +2 exact symmetry zero.
 p=db(A);r=db(R);diff=p-r
 delta_p=abs(p[-1]-p[-2]);delta_r=abs(r[-1]-r[-2])
 spread=delta_p+delta_r
 raw=abs(diff[-1])>3
 stable=((delta_p<=.5)&(delta_r<=.5)&(abs(p[-1]-p[0])<=1)&(abs(r[-1]-r[0])<=1)
         &np.all((abs(diff)>3)==raw,axis=0)&(abs(abs(diff[-1])-3)>spread))
 code=np.where(exclude(i),np.where(stable,np.where(raw,-1,1),0),2)
 return r[-1],p[-1],diff[-1],code,delta_r,delta_p,r[0]-r[-1],p[0]-p[-1],np.angle(A[-1]*np.conj(R[-1]),deg=True)
def assess(kind):
 summ=[];rows=[];traces=[]
 names=['reference_dbsm','assembly_dbsm','error_db','decision','reference_change_db','assembly_change_db','reference_coarse_minus_fine_db','assembly_coarse_minus_fine_db','phase_error_deg']
 for name,A,R,fr in load(kind):
  met,f,i,e=name.split('_')
  Z=diagnostics(A,R,i)
  for y,h,c in itertools.product(range(3),range(len(fr)),range(3)):
   k=['thin' if kind=='thin' else 'main',met,f,i,e,int(round(fr[h]*1000)),int(el[y]),['VV','HH','VH'][c]]
   z=np.stack([x[:,y,h,c] for x in Z],axis=1)
   ref,pred,err,code,dr,dp,*_=z.T
   rows.append(k);traces.append(z)
   for gate in (10,20,30,999):
    use=(code!=2)&(ref>=ref.max()-gate)
    n=use.sum()
    if not n:continue
    w=np.argmax(np.where(use,abs(err),-1));ix=use&(code==-1)
    v=np.argmax(np.where(ix,abs(err),-1)) if ix.any() else None
    summ.append(k+[gate,n,(use&(code==1)).sum(),ix.sum(),(use&(code==0)).sum(),(use&(abs(err)>3)).sum(),w,round(err[w],6),v,round(err[v],6) if ix.any() else None])
 with (dest/f'{kind}_cuts.csv').open('w',newline='') as fh:
  wr=csv.writer(fh);wr.writerow(['family','method','panels','inlet','exhaust','MHz','el','pol','window_db','looks','supported_pass','supported_miss','unresolved','raw_miss','max_abs_az','signed_worst_db','worst_supported_miss_az','signed_supported_miss_db']);wr.writerows(summ)
 # Retain per-azimuth metadata for the standalone chart and reproducible CSV export.
 np.savez(dest/f'{kind}_trace.npz',keys=np.asarray(rows),traces=np.asarray(traces),names=names)
 print(kind,len(rows),'cuts completed')
def concat(kinds):
 keys=[];Z=[]
 for kind in kinds:
  with np.load(dest/f'{kind}_trace.npz') as z:
   keys.extend(z['keys']);Z.append(z['traces'])
 return np.array(keys),np.vstack(Z)
def overview(kinds):
 keys,Z=concat(kinds)
 print('COLUMNS | family,method,MHz,[gate] n pass fail unresolved raw_miss worst_confirmed')
 def show(tags,M,gate):
  D=Z[M];a=keys[M];r,p,e,c,dr,dp,*_=D.transpose(2,0,1)
  u=(r>=r.max(axis=1,keepdims=True)-gate)&(c!=2)
  fail=(c==-1)&u;raw=(abs(e)>3)&u
  F=fail.sum()
  ix=np.unravel_index(np.where(fail,abs(e),-1).argmax(),r.shape)
  print(*tags,gate,u.sum(),(u&(c==1)).sum(),F,(u&(c==0)).sum(),raw.sum(),round(float(np.abs(e[u]).max()),3),'miss',*[(' '.join(a[ix[0],:]),ix[1],round(float(e[ix]),3),round(float(r[ix]),3)) if F else '-'])
 for lab in sorted(set(map(tuple,keys[:,[0,1,5]]))):
  x=np.all(keys[:,[0,1,5]]==lab,axis=1)
  for gate in [20,999]:show(lab,x,gate)
 for lab in sorted(set(map(tuple,keys[:,[0,1,2]]))):
  x=np.all(keys[:,[0,1,2]]==lab,axis=1)&(keys[:,5]!='750')
  if x.any():show(lab,x,20)
if __name__=='__main__':
 kinds=sys.argv[1:]
 for k in kinds:assess(k)
 overview(kinds)
