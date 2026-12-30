"""Only change the graded points immediately next to both ends of the mouth."""
from pair import *
def grade(points,vertices,width,sub):
    a=np.asarray(points)
    left,right=[np.min(np.linalg.norm(vertices-p,axis=1))<1.e-11 for p in (a[0],a[-1])]
    if not (left or right):return a
    if left and right and len(a)==2:a=np.vstack([a[0],a.mean(axis=0),a[1]])
    target=max(width/sub,1.e-6)
    def subdivide(x):
        length=np.linalg.norm(x[1]-x[0])
        n=max(0,int(np.ceil(np.log(length/target)/np.log(3.))))
        if not n:return x
        frac=3.**np.arange(-n,0)
        return np.vstack([x[0],x[0]+frac[:,None]*(x[1]-x[0]),x[1:]])
    if left:a=subdivide(a)
    if right:a=subdivide(a[::-1])[::-1].copy()
    return a
def lips(tag,f,sub=32,cap=8,unit='meters',step=5.,directory=None):
    _,h,x,w,*_=cases[tag]
    points=.001*np.array([[x-w/2,h/2],[x+w/2,h/2]])
    native=geo._grade_primitive_ends
    def finer(*a,**kw):
        return grade(native(*a,**kw),points,.001*w,sub)
    # pair.solve locally replaces this hook during the intact solve, copying
    # the actual graded list including the new vertices once and only once.
    with patch.object(geo,'_grade_primitive_ends',finer):
        return execute(tag,f,'match',cap,unit,step,directory or f'lip{sub}')
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('tag');a.add_argument('f',type=float)
    a.add_argument('--cap',type=int,default=8);a.add_argument('--sub',type=int,default=32)
    a.add_argument('--unit',default='meters');a.add_argument('--step',type=float,default=5.)
    a.add_argument('--directory')
    lips(**vars(a.parse_args()))
