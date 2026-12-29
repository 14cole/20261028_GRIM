"""t26.py TREE: per cut: how much surface, how much of it shown, and what counts as shown"""
src=open(__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/t21.py').read().split('for cover,cnt in')[0]; exec(src.replace('want=sys.argv[2:]','want=[]'))
import inspect
s=inspect.getsource(rb.find_round_body); a="""                    if best is None or on > best[0] + 1e-9:
                        best = on, *found, each, around"""; assert a in s
s=s.replace(a,"""                    sh,_on=shown_by(found[0], around[corner[some]], part); print('   least',least,'solids',len(each),'surface %.4f'%_surface(found[0]).sum(),'shown %.4f'%sh,'on %.4f'%on,'radius %.4f'%found[0][:,0].max(),'full triangles %.4f'%part[_on].sum(), 'of them not bare %.4f'%part[_on & ~bare[some]].sum())
"""+a)
exec(compile(s,'x','exec'),vars(rb))
import contextlib,io
def show(name,T):
    f=io.StringIO()
    with contextlib.redirect_stdout(f): b=rb.find_round_body(MeshShape(T).triangles)
    rows_=f.getvalue().splitlines(); print(name,len(rows_),'cuts with an outline, radius',b.outline[:,0].max()); seen=set()
    for r in rows_:
        k=(r.split('radius')[1][:6],r.split('solids')[1][:3])
        if k not in seen: seen.add(k); print(r, '×',sum((x.split('radius')[1][:6],x.split('solids')[1][:3])==k for x in rows_))
show('feet 85 deg, 5 mm, 36 sides, body in steps of 50 mm',np.concatenate([p[1] for p in O]+[footed(R,.005,.05,.3,85,10+90*i,.12) for i in range(4)]))
one2=rev(one,24,3,None)
show('the same, body of 24 sides in long triangles',np.concatenate([one2]+[footed(R,.005,.05,.3,85,10+90*i,.12) for i in range(4)]))
show('the same, feet 4 mm of 24 sides',np.concatenate([p[1] for p in O]+[footed(R,.004,.05,.3,85,10+90*i,.12,24) for i in range(4)]))
show('the same, turned by 20 deg',np.concatenate([p[1] for p in O]+[footed(R,.005,.05,.3,85,30+90*i,.12) for i in range(4)]))
