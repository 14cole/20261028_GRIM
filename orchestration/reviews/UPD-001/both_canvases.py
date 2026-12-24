"""Do both canvases keep the right name when the user goes back and forth between Plotting, ISAR and PPT?"""
from gui import *
w=window(); add(w,scene(naz=61),'Alpha')
def draw(which, call):
    w._show_plot_workspace(which); spin(80); select(w,[0]); pick(w.list_pol,[0]); pick(w.list_elev,[0]); pick(w.list_az); pick(w.list_freq, None if which=='isar' or call in ('_plot_waterfall','_plot_frequency') else [3])
    getattr(w,call)(); settle(w); wait(lambda: not busy(w)); print('  drew',which,call,'|',w.status.currentMessage()[:70])
def cap(tag):
    tab(w,'PPT'); w.ppt_workspace._fill_figure_menu(); m=[a.text() for a in w.ppt_workspace._figure_menu.actions()]
    out=[]
    for key in ('plotting','isar'):
        try: out.append(key+': '+w.ppt_workspace._figure_source.capture(key)[0])
        except Exception as e: out.append(key+': REFUSED '+str(e)[:90])
    print(tag,m,out)
draw('plotting','_plot_azimuth_rect'); cap('azimuth only')
draw('isar','_plot_isar_image'); cap('then ISAR')
draw('plotting','_plot_waterfall'); cap('then waterfall')
draw('plotting','_plot_frequency'); w._show_plot_workspace('isar'); spin(80); cap('frequency, seen from ISAR')
w._show_plot_workspace('plotting'); spin(50); w._plot_compare(); settle(w); w._show_plot_workspace('isar'); spin(80); cap('compare refused, seen from ISAR')
w._show_plot_workspace('plotting'); spin(50); draw('plotting','_plot_azimuth_polar'); cap('polar')
sys.stdout.flush(); os._exit(0)
