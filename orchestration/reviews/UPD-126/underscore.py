"""UPD-126: are runs whose names begin with an underscore left out of the legends? (Matplotlib does so with labels that begin with one.)

    WORK=EMPTY_FOLDER PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST python underscore.py
"""
import sys

sys.argv[1:] = [__import__('os').environ['WORK'] + '/pictures', 'nothing']
exec(compile(open(__file__.replace('underscore.py', 'legend_cases.py'), encoding='utf-8').read().split("\nfor part in sys.argv")[0].replace('Path(__file__)', f'Path({__file__!r})'), 'legend_cases.py', 'exec'))

names = ['_first', 'second', '_third']
fresh(files(names, azimuths=np.arange(0., 20.)), view=VIEWS[3])
print('names:', names)
print('I/Q repeated runs:', entries())
for part in ('azimuth_rect', 'azimuth_polar', 'frequency', 'elevation_sweep', 'compare'):
    controls = window._plot_controls_by_tab['plotting']
    if part not in controls:
        print(part, 'has no button')
        continue
    window.list_az.selectAll(), pick(window.list_freq, [0])
    controls[part].click()
    settle(window, .4)
    window.plot_canvas.draw()
    print(f'{part}: {[text for ax in window.plot_figure.axes for text in entries(ax)]}', flush=True)
window.close()
leave(0)
