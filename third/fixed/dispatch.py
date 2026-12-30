"""Resume a subset under a limited CPU quota. No model or acceptance changes."""
from run import run,todo,root
import sys
def jobs(task):
    if task=='end':
        order=todo[19:][::-1]
    elif task=='middle':
        order=todo[3:19]
    else:raise ValueError(task)
    for t,f in order:
        dst=root/'data'/f'{t}_{f:g}_meters_1_screen.json'
        if not dst.exists():
            run(t,f,mode='fixed')
if __name__=='__main__':jobs(sys.argv[1])
