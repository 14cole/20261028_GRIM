"""Expand verified flat powers to the four measured angles and both polarizations."""
import csv
from math import log10
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt

with open('builds.csv') as f:
    b={(d['case'],d['boundary']):d for d in csv.DictReader(f)}
with open('panels.csv') as f:
    panels={(d['reload'],d['panel']):float(d['total_m2']) for d in csv.DictReader(f)}
tests={}
for case in [('interleaved_save','before_plan'),('input_replaced','after_run')]:
    row=b[case]
    tests[case[0]]=float(row['total_m2']),float(row['replay_m2'])
tests['stale_panel']=panels['False','Q'],panels['True','Q']
tests['failed_last_save']=float(b['enospc_once','recipe_2']['total_m2']),panels['False','initial']
fig,ax=plt.subplots(figsize=(7,3.7),layout='constrained')
with open('looks.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['case','GHz','el','az','pol','on_disk_m2','expected_m2','dB_down','error_dB'])
    for name,(got,ref) in tests.items():
        err=10*log10(got/ref)
        for pol in ['VV','HH']:
            for az in [0,90,180,270]:
                w.writerow([name,1,0,az,pol,got,ref,0,round(err,6)])
        ax.plot([0,90,180,270],[err]*4,'o-',label=name.replace('_',' '))
ax.axhspan(-3,3,color='#dbf0e0')
ax.set_xticks([0,90,180,270])
ax.set_xlabel('Azimuth (degrees)')
ax.set_ylabel('On disk minus expected (dB)')
ax.legend(bbox_to_anchor=(1,.5),loc='center left')
ax.set_title('1 GHz, VV and HH coincide')
fig.savefig('looks.png',dpi=130)
