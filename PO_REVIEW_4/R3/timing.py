"""Fresh process per method. Also check the effect of the last search bracket."""
import subprocess,sys,csv
from po import solve,db,np,HERE
if len(sys.argv)==1:
    with open(HERE/'timing.csv','w') as out:
        out.write('method,case,bounce,offset_um,cpu_s,wall_s,peak_MiB,batch_max_dB\n')
        out.flush()
        for method in ('stock','checked','taper','unstable'):
            subprocess.run([sys.executable,'-B',__file__,method],check=True,stdout=out)
else:
    method=sys.argv[1]
    writer=csv.writer(sys.stdout,lineterminator='\n')
    for name in ['B','D']:
        for bounce in [1,None]:
            for um in [0.,1.]:
                a,z=solve(name,um,bounce,method)
                b,y=solve(name,um,bounce,method,True)
                writer.writerow([method,name,bounce or 'auto',um,*z[-3:],np.max(abs(db(a)-db(b)))])
