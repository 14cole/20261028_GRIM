from study import *
def db(v):return 20*np.log10(np.maximum(abs(v),1e-20))+10*np.log10(4*np.pi)
def exclude(i):
 # Exact symmetry nulls of the physical targets, not guaranteed by a diagonal triangulation
 mask=np.ones((360,3,1,3),bool);mask[:,0,0,2]=False
 if i=='none':mask[[0,180],:,0,2]=False
 return mask
def quick(frequency,level,singles=True):
 vals=read(level,[frequency],kinds=None if singles else FINS)
 for method in ['transfer','matched','single','pair']:
  rows=[]
  for name,ids in plans().items():
   met,f,i,e=name.split('_')
   if met!=method or not all(v in vals for v in ids):continue
   ref=db(vals[key(f,i,e)]);x=db(predict(vals,ids))-ref
   use=(ref>=ref.max(axis=0,keepdims=True)-20)&exclude(i)
   tail=abs(x)>3
   rows.append([*np.sum(use&tail,axis=(0,1,2)),*np.sum(use,axis=(0,1,2)),np.max(abs(x[use]))])
  if rows:
   print(frequency,level,method,np.sum(rows,axis=0)[:-1].astype(int),np.max(rows,axis=0)[-1])
if __name__=='__main__':
 for f in freq:
  for l in (0,.5,1):
   if path(f,l,'wing').exists():quick(f,l,path(f,l,'single').exists())
