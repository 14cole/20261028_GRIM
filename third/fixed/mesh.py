"""Show geometrical differences between nominally matched exterior meshes."""
from analyze import root,score,np,json,methods,save
def stats():
    rows=[]
    for path in (root/'data').glob('*.json'):
        if path.stem.endswith('_fixed') and path.with_name(path.name.replace('_fixed.json','_screen.json')).exists():continue
        m=json.loads(path.read_text());t=m['tag'];f=m['f'];d=np.load(path.with_suffix('.npz'))
        w,h,x,y,*_=score.cases[t]
        corners=(x-y/2,x+y/2)
        for mode,(i,j) in methods.items():
            if mode+'_diff' not in d:continue
            def get(k):return d[k+'_edges']*1000
            def lines(k):return set(map(tuple,np.round(get(k),decimals=9)))
            a=get(i);b=get(j)
            diff=lines(i)^lines(j)
            def lip(e):
                return max(min(abs(x-c) for c in corners) for x in (e[0],e[2]))
            max_sep=max((lip(p) for p in diff),default=0)
            unequal_away=sum(1 for p in diff if abs(p[1]-h/2)>1e-8 or abs(p[3]-h/2)>1e-8)
            rows.append(dict(case=t,GHz=f,method=mode,exact=np.array_equal(a,b),same_rounded=not diff,
                             n_filled=len(a),n_plain=len(b),unmatched_directed=len(diff),not_on_top=unequal_away,
                             max_distance_from_lips_mm=max_sep,
                             min_filled_mm=np.linalg.norm(a[:,:2]-a[:,2:],axis=1).min(),
                             min_intact_mm=np.linalg.norm(b[:,:2]-b[:,2:],axis=1).min()))
    save('mesh.csv',sorted(rows,key=lambda r:(r['case'],r['GHz'],r['method'])))
if __name__=='__main__':stats()
