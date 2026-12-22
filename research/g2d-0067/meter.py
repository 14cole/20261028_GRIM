"""One single-threaded child per lane. Keep cold/warm ordering balanced."""
from campaign import run,variants,Path,sys,os,time
def trial(root,k,a,rep,backend='compressed',threads=1,kit='lab'):
    d=Path(root)/k
    tag=f'time{rep}{a}'
    if (d/(tag+'.cpu')).exists():
        raise FileExistsError(tag)
    before=os.times()
    run(d,k,a,tag,rep=0,threads=threads,backend=backend,kit=kit)
    after=os.times()
    used=(after.children_user-before.children_user)+(after.children_system-before.children_system)
    (d/(tag+'.cpu')).write_text(str(used)+'\n')
if __name__=='__main__':
    if sys.argv[1]=='scale':
        for k,order in [('wideinsert_16_2.5',['late','parent','early']),('wideember_8.2_2',['parent','early','late'])]:
            for a in order:
                limit=Path('/sys/fs/cgroup/memory.max')
                if limit.exists() and limit.read_text().strip()!='max':
                    for i in range(200):
                        if int(limit.read_text())-int(Path('/sys/fs/cgroup/memory.current').read_text())>5*1024**3:
                            break
                        time.sleep(2)
                    else:raise MemoryError('host headroom')
                trial('scale',k,a,0,backend='automatic')
    else:
        lanes=[['notch','insert','gap','stack'],['shield','magnet','offsetP2','finP3'],
               ['loose','prism','bridge','extreme']]
        for i,k in enumerate(lanes[int(sys.argv[1])]):
            order=variants.copy()
            if i%2:order.reverse()
            for j in range(3):
                for a in order:trial('time',k,a,j)
                order=order[1:]+order[:1]
