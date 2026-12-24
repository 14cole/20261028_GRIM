"""Captured figure carries the name of a plot that was refused or cancelled, not the plot on the canvas."""
from gui import *
w=window(); add(w,scene(),'Alpha'); add(w,scene(naz=1441,nf=401,pts=((.1,0,1.),)),'Big'); 
src=w.ppt_workspace._figure_source; ctx=w._plot_contexts['plotting']
def draw_az():
    w._show_plot_workspace('plotting'); select(w,[0]); pick(w.list_pol,[0]); pick(w.list_elev,[0]); pick(w.list_az); pick(w.list_freq,[3]); w._plot_azimuth_rect(); settle(w)
def cap(tag):
    tab(w,'PPT'); w.ppt_workspace._fill_figure_menu(); m=[a.text() for a in w.ppt_workspace._figure_menu.actions()]
    ok=w.ppt_workspace.add_figure_to_deck('plotting')
    s=w.ppt_workspace._preview_plan.slides[-1] if ok else None
    ax=ctx.plot_figure.axes[0]
    print(f'{tag}: menu={m} slide title={s and s.title!r}; canvas really shows {len(ctx.plot_figure.axes)} axes, x={ax.get_xlabel()!r} y={ax.get_ylabel()!r} lines={len(ax.lines)} images={len(ax.images)} meshes={len(ax.collections)}  section={w.ppt_workspace.deck_sections()[-1].label!r} err={w.ppt_workspace.last_error!r}')
draw_az(); cap('0_azimuth')
draw_az(); pick(w.list_elev,[]); w._plot_waterfall(); settle(w); print('status:',w.status.currentMessage()); cap('1_waterfall_refused')
draw_az(); w._plot_compare(); settle(w); print('status:',w.status.currentMessage()); cap('2_compare_refused')
# mid-job: large waterfall, leave to PPT at once
draw_az(); select(w,[1]); pick(w.list_pol); pick(w.list_elev); pick(w.list_az); pick(w.list_freq); w._plot_waterfall(); print('pending',busy(w),w.status.currentMessage()); cap('3_left_while_computing'); settle(w)
sys.stdout.flush(); os._exit(0)
