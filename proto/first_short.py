"""Short inputs can also be repeated using one fresh fork per selector."""
from first_run import *
import runpy,traceback
folder=scratch('first_short')
(folder/'src').symlink_to(tree)
os.environ.update(environment(folder))
os.chdir(folder)
sys.path.insert(0,str(folder))
import scipy.integrate,scipy.special,scipy.optimize
for key in 'wording witness dielectric corners drift additional F cutoff E sensitivity limits verification switch acceptance pages'.split():
    child=os.fork()
    if child==0:
        with open('out/'+key+'.txt','w') as fp:
            os.dup2(fp.fileno(),1)
            os.dup2(fp.fileno(),2)
            sys.argv=['compare.py',key]
            try:runpy.run_path('compare.py',run_name='__main__')
            except BaseException:traceback.print_exc();os._exit(1)
            os._exit(0)
    print(key,os.waitpid(child,0)[1],flush=True)
