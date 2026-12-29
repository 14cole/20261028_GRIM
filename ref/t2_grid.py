from t2 import *
def design():
    for n in (3,5,7):
        for R,fac in itertools.product((335.,375.,415.),(.5,.75,1.)):
            lay=mirror(n,.97193,4)
            lay[-1][0]*=fac
            c=dict(n=n,R=R,layers=lay,tol=[.055,0,0],GHz=[F],shift=.97193)
            p=np.linspace(.945,1.055,100001)
            y=db(response(c,np.stack([p,p*0+1,p*0+1]),F))
            r=dict(dense_max=float(y.max()),at=float(p[y.argmax()]))
            if fac==1.:
                r.update(root=ivshort(c),db=0.)
            else:
                r.update(db=r['dense_max'])
            print(n,R,fac,r['db'])
            yield {**c,**r,'fac':fac}
if __name__=='__main__':
    Path('cases/t2_grid.json').write_text(json.dumps(list(design()),indent=1)+'\n')
