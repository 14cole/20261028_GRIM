import sys, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from scipy.special import jv, hankel2
lam=1.0; k=2*np.pi/lam; a=2.0*lam; N=40
x=np.linspace(-8,14,880); y=np.linspace(-8,8,640); X,Y=np.meshgrid(x,y)
R=np.hypot(X,Y); P=np.arctan2(Y,X); out=R>=a
Ei=np.exp(-1j*k*X)                      # plane wave travelling toward +x (exact series for a metal circle, E along the axis)
Es=np.zeros_like(Ei); Rm=np.where(out,R,a)
n=np.arange(-N,N+1)
for m in n:
    Es+= -(1j**(-m))*jv(m,k*a)/hankel2(m,k*a)*hankel2(m,k*Rm)*np.exp(1j*m*P)
Et=Ei+Es
mask=lambda F: np.ma.masked_where(~out,F)
div=LinearSegmentedColormap.from_list("d",["#1f5fbf","#efefef","#c8372d"])
seq=LinearSegmentedColormap.from_list("s",["#f4f7fb","#1f5fbf","#0b2a5c"])
fig=plt.figure(figsize=(14,9.6),dpi=160); fig.patch.set_facecolor("white")
gs=fig.add_gridspec(2,6,height_ratios=[1,1],hspace=0.5,wspace=0.5)
ink="#1a1a1a"; sub="#555555"
def panel(ax,F,cmap,vmin,vmax,title,note):
    im=ax.imshow(mask(F),extent=[x[0],x[-1],y[0],y[-1]],origin="lower",cmap=cmap,vmin=vmin,vmax=vmax)
    ax.add_patch(plt.Circle((0,0),a,color="#8a8a8a",zorder=3)); ax.text(0,0,"metal",ha="center",va="center",color="white",fontsize=9,zorder=4)
    ax.set_title(title,loc="left",fontsize=12.5,color=ink,fontweight="bold",pad=22)
    ax.text(0,1.02,note,transform=ax.transAxes,fontsize=9.5,color=sub,va="bottom")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_visible(False)
    ax.annotate("",xy=(-4.6,-6.9),xytext=(-7.6,-6.9),arrowprops=dict(arrowstyle="-|>",color=ink,lw=1.4),zorder=5)
    ax.text(-7.6,-6.3,"wave travels this way",fontsize=8.5,color=ink,bbox=dict(fc="white",ec="none",pad=1.5,alpha=0.85))
    return im
a1=fig.add_subplot(gs[0,0:2]); a2=fig.add_subplot(gs[0,2:4]); a3=fig.add_subplot(gs[0,4:6])
im1=panel(a1,Ei.real,div,-1.6,1.6,"1  Incident wave","Same strength everywhere, even behind the object")
panel(a2,Es.real,div,-1.6,1.6,"2  Field radiated by the surface currents","Strong beam straight ahead; weaker ripples elsewhere")
im3=panel(a3,np.abs(Et),seq,0,2,"3  Sum of 1 and 2: what is really there","Near zero behind the object: the shadow")
a2.annotate("forward beam:\nopposite sign to\nthe incident wave",xy=(8,0.3),xytext=(5.6,4.6),fontsize=9,color=ink,ha="left",bbox=dict(fc="white",ec="none",pad=2.5),arrowprops=dict(arrowstyle="-",color=ink,lw=0.8))
a3.text(7.5,0,"shadow",fontsize=11,color=ink,ha="center",va="center")
a3.annotate("ripples: incoming and\nreflected waves overlap",xy=(-4.5,1.5),xytext=(-7.6,5.4),fontsize=9,color=ink,bbox=dict(fc="white",ec="none",pad=2.5),arrowprops=dict(arrowstyle="-",color="white",lw=1))
c1=fig.colorbar(im1,ax=[a1,a2],orientation="horizontal",fraction=0.045,pad=0.04,aspect=50); c1.set_label("field at one instant (blue = negative, grey = zero, red = positive)",fontsize=9,color=sub); c1.outline.set_visible(False)
c3=fig.colorbar(im3,ax=a3,orientation="horizontal",fraction=0.045,pad=0.04,aspect=25); c3.set_label("field strength (incident wave = 1)",fontsize=9,color=sub); c3.outline.set_visible(False)
# 4: the cancellation along the centre line behind the object
a4=fig.add_subplot(gs[1,0:4]); xs=np.linspace(a,14,1200)
ei=np.exp(-1j*k*xs); es=sum(-(1j**(-m))*jv(m,k*a)/hankel2(m,k*a)*hankel2(m,k*xs) for m in n)
m=(xs>5)&(xs<9)
a4.plot(xs[m],ei[m].real,color="#c8372d",lw=2); a4.plot(xs[m],es[m].real,color="#1f5fbf",lw=2); a4.plot(xs[m],(ei+es)[m].real,color=ink,lw=2)
a4.text(9.05,0.95,"incident",color=ink,fontsize=9.5,va="center"); a4.plot([9.02],[0.95],marker="s",color="#c8372d",ms=0)
a4.text(9.05,ei[m].real[-1],"",fontsize=9)
a4.legend(["incident wave","field from the currents","sum"],loc="upper center",bbox_to_anchor=(0.5,-0.14),ncol=3,frameon=False,fontsize=9.5)
a4.texts[0].remove()
a4.set_title("4  On the centre line behind the object, the two waves are mirror images",loc="left",fontsize=12.5,color=ink,fontweight="bold",pad=22)
a4.text(0,1.02,"Crest meets trough at every point, so the sum stays near zero",transform=a4.transAxes,fontsize=9.5,color=sub,va="bottom")
a4.set_xlabel("distance behind the object's centre, in wavelengths",fontsize=9.5,color=sub); a4.set_ylim(-1.3,1.3); a4.set_yticks([-1,0,1])
a4.grid(axis="y",color="#e6e6e6",lw=0.8); a4.tick_params(colors=sub,length=0,labelsize=9)
for s in a4.spines.values(): s.set_visible(False)
# 5: how much the currents radiate in each direction
a5=fig.add_subplot(gs[1,4:6],projection="polar"); ph=np.linspace(0,2*np.pi,1441)
F=sum((1j**(-m))*jv(m,k*a)/hankel2(m,k*a)*(1j**m)*np.exp(1j*m*ph) for m in n); A=np.abs(F); A/=A.max()
a5.plot(ph,A,color="#1f5fbf",lw=2); a5.fill(ph,A,color="#1f5fbf",alpha=0.12)
a5.set_yticks([0.5,1.0]); a5.set_yticklabels([]); a5.set_xticks([0,np.pi/2,np.pi,3*np.pi/2]); a5.set_xticklabels(["straight\nahead","","back toward\nthe source",""],fontsize=9,color=ink)
a5.grid(color="#e0e0e0",lw=0.8); a5.spines["polar"].set_visible(False)
a5.set_title("5  Where the currents radiate",loc="left",fontsize=12.5,color=ink,fontweight="bold",pad=46,x=-0.1)
a5.text(-0.1,1.16,"Strength by direction; the largest lobe is straight ahead",transform=a5.transAxes,fontsize=9.5,color=sub,va="bottom")
bk=A[np.argmin(abs(ph-np.pi))]
fig.suptitle("How a shadow forms: the incident wave is not blocked, it is cancelled",x=0.125,ha="left",fontsize=15,color=ink,fontweight="bold",y=0.955)
fig.text(0.125,0.012,"Exact solution for a metal circular cylinder four wavelengths across, electric field along the axis. Illustration only; not a GHOST output.",fontsize=8.5,color=sub)
fig.savefig(sys.argv[1],bbox_inches="tight",facecolor="white")
print("back/forward amplitude ratio",bk, "min |Et| on axis 2.2..6:",np.abs(ei+es)[(xs>2.2)&(xs<6)].max())
