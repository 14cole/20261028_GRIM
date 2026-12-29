from combined import *
def original():
 from start import read_surface_blocks,rocket
 return read_surface_blocks(str(rocket))[0]*.0254
def refine(t,cut):
 # Mark all edges longer than a common cutoff. Use shared midpoints, and a shorter diagonal if two are cut.
 if cut==0:return t
 result=[]
 for tri in t:
  sides=np.linalg.norm(tri-np.roll(tri,-1,axis=0),axis=1)
  flags=sides>cut+1.e-13
  n=flags.sum()
  if not n:result.append(tri);continue
  k=0 if n==3 else (np.where(flags)[0][0] if n==1 else (np.where(~flags)[0][0]+1)%3)
  a,b,c=np.roll(tri,-k,axis=0);p,q,r=(a+b)/2,(b+c)/2,(c+a)/2
  if n==1:result.extend([[a,p,c],[p,b,c]])
  if n==2:
   result.append([p,b,q])
   if np.linalg.norm(a-q)<=np.linalg.norm(c-p)+1.e-13:result.extend([[a,p,q],[a,q,c]])
   else:result.extend([[a,p,c],[p,q,c]])
  if n==3:result.extend([[a,p,r],[p,b,q],[r,q,c],[p,q,r]])
 return np.array(result)
def measure(t):
 v,w,u=t.transpose(1,0,2)
 return np.linalg.norm(np.cross(w-v,u-v),axis=1).sum()/2,np.sum(v*np.cross(w,u))/6
def shape(cut):
 t=original();before=measure(t)
 for c in cut.split('+'):t=refine(t,float(c)/1000)
 assert np.allclose(measure(t),before,rtol=1e-12,atol=0.)
 ne=mesh(t)[-1];order(t,4)
 print(cut,len(t),ne,measure(t),flush=True)
 return t
if __name__=='__main__':
 for case in sys.argv[1:]:
  if case=='check':
   for c in ['0','72','65','55','48','40','38','35','30','20','15','8','48+35']:shape(c)
  elif case=='po':
   from start import m,rocket
   from ghost_backend.execution import options
   options.fresh_cpu_budget=lambda **kw:1
   for frequency in [1,3]:
    for hybrid in [False,True]:
     tic=time.process_time()
     p=Path('rocket_%d_%s.grim'%(frequency,'hyb' if hybrid else 'all'))
     info=m.estimate_body_from_mesh(rocket,units='inches',output_grim=p,frequencies_ghz=[frequency],azimuths_deg=A,elevations_deg=E,round_body=hybrid)
     print(frequency,hybrid,time.process_time()-tic,info['warnings'],flush=True)
  else:
   f,cut,mode=case.split('/')
   weights={'e':(1.,),'m':(0.,),'both':(0.,.5,1.),'fine':(1.,)}[mode]
   amps,q=system(shape(cut),float(f),4,weights=weights,quality=(mode=='fine'),cond=True)
   np.savez('r_'+case.replace('/','_')+'.npz',amp=amps,info=q)
