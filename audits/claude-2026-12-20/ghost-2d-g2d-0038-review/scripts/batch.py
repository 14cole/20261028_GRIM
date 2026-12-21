import sys, subprocess
from concurrent.futures import ThreadPoolExecutor
root, jobs, workers = sys.argv[1], sys.argv[2], int(sys.argv[3])
items = [l.rstrip('\n').split('\t') for l in open(jobs) if l.strip()]
def one(it):
    r = subprocess.run(['bash', root+'/s/run1.sh', it[0], it[1]]); print(it[0], r.returncode, flush=True)
with ThreadPoolExecutor(workers) as ex: list(ex.map(one, items))
open(root+'/o/'+jobs.split('/')[-1]+'.done', 'w').write('ok\n')
