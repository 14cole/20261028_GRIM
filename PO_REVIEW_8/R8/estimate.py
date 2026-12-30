"""Plot single-process capacity versus the geometry parameter, separately from accuracy."""
from model import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter
from matplotlib.lines import Line2D

def plot(d):
    navy='#162c43'
    blue='#146181'
    rust='#b25126'
    green='#117764'
    fig,axes=plt.subplots(2,2,figsize=(13.5,8.1),gridspec_kw={'width_ratios':[1,2.6]})
    fig.subplots_adjust(left=.073,right=.972,bottom=.089,top=.85,hspace=.35,wspace=.22)
    fig.suptitle('10 GHz four-fin vehicle    /    One process, one worker',x=.073,y=.99,
                 color=navy,fontsize=17,weight='bold',ha='left')
    for i,(metric,unit,scale) in enumerate([('GB','Peak RAM (decimal GB)',1),('cpu_s','CPU time (minutes)',60)]):
        for j,ax in enumerate(axes[i]):
            z=d[d.g<=7] if not j else d
            ax.plot(z.g,z['pred_'+metric]/scale,lw=2.5,color=blue,zorder=4)
            ax.plot(z.g,z['stress_'+metric]/scale,lw=1.7,color=rust,ls='--',zorder=5)
            if i==0:
                ax.plot(z.g,z.arrays_GB,lw=1.6,color=navy,ls=':')
                ax.plot(z.g,z.extra_copy_GB,lw=1.35,color=rust,ls='-.')
                if j:
                    for level,desc in [(25.6,'80% of 32 GB'),(51.2,'80% of 64 GB')]:
                        ax.axhline(level,c='#80929b',lw=1)
                        ax.text(5.1,level+1.8,desc,fontsize=9,color=navy)
            else:
                ax.fill_between(z.g,z.pred_cpu_s/60,z.stress_cpu_s/60,color='#f6dfc8',alpha=.5)
                if j:
                    ax.set_yscale('log')
                    ax.set_yticks([3,10,30,100,300,1000,3000])
                    ax.yaxis.set_major_formatter(ScalarFormatter())
                    ax.set_title('CPU time across the counted meshes   /   logarithmic scale',loc='left',fontsize=10,color=navy)
                ax.set_xlabel('Band parameter g',fontsize=10)
            a=d[d.g<7]
            ax.scatter(a.g,a['actual_'+metric]/scale,s=58,color=navy,zorder=6)
            hold=d[d.g==7]
            ax.scatter(hold.g,hold['actual_'+metric]/scale,s=80,marker='D',color=green,zorder=7)
            ax.set_xticks(z.g)
            if not j:
                ax.set_ylabel(unit,color=navy)
                ax.set_title('Calibration and check',loc='left',fontsize=10,color=navy)
                ax.set_xlim(4.75,7.25)
            elif i==0:
                ax.set_title('Peak RAM across the counted meshes',loc='left',fontsize=10,color=navy)
                ax.set_ylim(bottom=0)
            ax.set_axisbelow(True)
            ax.grid(color='#cbd4db',lw=.6,alpha=.7)
            ax.spines[['top','right']].set_visible(False)
            ax.tick_params(labelsize=9)
    key=[Line2D([0],[0],color=c,marker=m,ls=l,lw=2,label=title) for c,m,l,title in [
         (navy,'o','None','Measured'),(green,'D','None','Held back'),
         (blue,None,'-','Projection'),(rust,None,'--','Stress case'),
         (rust,None,'-.','One extra copy'),(navy,None,':','Live arrays only')]]
    fig.legend(handles=key,ncol=6,frameon=False,loc='upper left',bbox_to_anchor=(.065,.953),fontsize=10)
    fig.savefig(HERE/'capacity.png',dpi=135)
    plt.close(fig)

def main():
    d=validate(predict(pd.read_csv(HERE/'geometry.csv',float_precision='round_trip')))
    d.to_csv(HERE/'projection.csv',index=False)
    limits=budgets(d)
    limits.to_csv(HERE/'budgets.csv',index=False)
    print(d[['g','pred_GB','actual_GB','pred_cpu_s','actual_cpu_s','GB_error_pct','cpu_s_error_pct']].to_string(index=False))
    print(limits.to_string(index=False))
    plot(d)

if __name__=='__main__':main()
