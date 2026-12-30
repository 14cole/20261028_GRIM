"""Collect variants without repeating filled and intact fields already in data."""
from run import run,solve,root,np,json,todo,targets,sys
from pathlib import Path
def extra(t,f):
    base=root/'data'/f'{t}_{f:g}_meters_1_fixed'
    new=root/'data'/f'{t}_{f:g}_meters_1_screen'
    if Path(str(new)+'.json').exists():return
    if not Path(str(base)+'.json').exists():return
    m=json.loads(Path(str(base)+'.json').read_text())
    values=dict(np.load(Path(str(base)+'.npz')))
    def add(key,kind,sub=0,replay=None):
        z,e,g,i=solve(t,f,kind,sub=sub,replay=replay)
        values[key]=z;values[key+'_edges']=e;m[key]=i
        return g
    def delta(label,key1,key2):
        m[label+'_equal']=np.array_equal(values[key1+'_edges'],values[key2+'_edges'])
        values[label+'_diff']=values[key1]-values[key2]
    add('simple','one');delta('one','filled','simple')
    maps=add('filled32','fill',32)
    add('intact32','plain',32)
    delta('lip32','filled32','intact32')
    if m['lip32_equal']:
        values['copy']=values['intact32'];values['copy_edges']=values['intact32_edges'];m['copy']=m['intact32']
    else:add('copy','plain',replay=maps)
    delta('shared','filled32','copy');assert m['shared_equal']
    m['mode']='screen';m['reused']='fixed'
    np.savez(Path(str(new)+'.npz'),**values)
    Path(str(new)+'.json').write_text(json.dumps(m,indent=1)+'\n')
    print(new.name,flush=True)
if __name__=='__main__':
    if sys.argv[1:] and sys.argv[1]=='controls':
        for t,f in targets[0:3][::-1]:
            for unit,factor in [('inches',1),('meters',1.5)]:
                run(t,f,unit,factor,mode='fixed',output='checks')
    else:
        for t,f in todo:
            if not sys.argv[1:] or t in sys.argv[1:]:extra(t,f)
