"""Re-execute archived fault injectors only in a disposable snapshot."""
from first_run import *
folder=scratch('first_mut')
snapshot=folder/'src'
with zipfile.ZipFile(root/'grim.zip') as z:
    for f in z.infolist():
        if f.filename.startswith(('tools/FREDDY/','tools/GHOST/')):z.extract(f,snapshot)
(snapshot/'open').mkdir()
(snapshot/'open/tools').symlink_to(snapshot/'tools')
env=environment(folder)
def work(line):
    script, *keys=line.split()
    for k in keys:sub(folder,[script+'.py',k],script+'-'+k,env,370)
with ThreadPoolExecutor(2) as pool:
    list(pool.map(work,['mutate A B C D E F G H','suite_mutations inch vacuum phase range warning refinement baseline pass']))
