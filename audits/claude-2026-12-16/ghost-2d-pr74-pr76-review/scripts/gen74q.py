R='SCRATCH'
with open('l74q.txt','w') as f:
    for rep in (1,2):
        for d in (1,2,3):
            for tree,v in (('main','standard'),('p74','standard'),('p74','core'),('main','core'),('p74','flip_both')):
                tag='q_eggmid_p%d_%s_%s_r%d'%(d,tree,v,rep)
                f.write('%s %s/t/%s/tools/GHOST OUT variant=%s shape=egg file=%s/geo/egg_mid.geo f=1 degree=%d method=compressed threads=1 step=5 save=%s/out/q/%s.npz\n'%(tag,R,tree,v,R,d,R,tag))
    for tree,v in (('p74','core'),('p74','flip_both'),('p74','standard')):
        for extra,name in (('env=GHOST_HMATRIX_EXPERIMENT:weighted','weighted'),):
            tag='q_eggmid_p1_%s_%s_%s'%(tree,v,name); f.write('%s %s/t/%s/tools/GHOST OUT variant=%s shape=egg file=%s/geo/egg_mid.geo f=1 degree=1 method=compressed threads=1 step=5 %s save=%s/out/q/%s.npz\n'%(tag,R,tree,v,R,extra,R,tag))
