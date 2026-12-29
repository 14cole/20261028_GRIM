"""Let expensive selectors finish. The original 4x24 loop is split by share ceiling."""
from first_run import *
folder=root/'out/first'
s=(folder/'compare.py').read_text()
def repeat(part):
    filename='compare.py'
    if part.startswith('fibers-'):
        h=part.split('-')[1]
        filename=part+'.py'
        loop='for hi in [1,.01,.003,.001]:'
        assert s.count(loop)==1
        (folder/filename).write_text(s.replace(loop,f'for hi in [{h}]:'))
    sub(folder,[filename,part.split('-')[0]],'retry-'+part,environment(folder),None)
with ThreadPoolExecutor(2) as pool:
    list(pool.map(repeat,sys.argv[1:] or ['fibers-1','fibers-.01','fibers-.003','fibers-.001']))
