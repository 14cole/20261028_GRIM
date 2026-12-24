"""Click a plot, open the PPT tab while it is being prepared, copy the figure: what name does the old picture get?"""
from gui import *
w=window(); add(w,scene(),'Alpha'); add(w,scene(naz=1441,nf=401),'Big'); ctx=w._plot_contexts['plotting']; src=w.ppt_workspace._figure_source
def sel(r,fr=None): w._show_plot_workspace('plotting'); select(w,[r]); pick(w.list_pol); pick(w.list_elev); pick(w.list_az); pick(w.list_freq,fr)
for mode in ('waterfall','range_freq','az_vs_range','azimuth_polar','frequency','cdf','elevation_sweep'):
    sel(0,[3]); w._plot_azimuth_rect(); settle(w)
    sel(1); w._render_plot_mode(mode); a=ctx.session.state.get('_ordinary_plot_pending'); st0=w.status.currentMessage()[:60]
    w.main_tabs.setCurrentWidget(w.ppt_workspace); b=ctx.session.state.get('_ordinary_plot_pending')
    try: l,s=src.capture('plotting'); r=f'copied as {l!r}'
    except Exception as e: r='refused: '+str(e)
    t=len(ctx.plot_figure.axes); print(f'{mode:15s} pending in Plotting={a} ({st0}); after opening PPT pending={b}; {r}; canvas still azimuth plot={[x.get_xlabel() for x in ctx.plot_figure.axes]}')
sys.stdout.flush(); os._exit(0)
