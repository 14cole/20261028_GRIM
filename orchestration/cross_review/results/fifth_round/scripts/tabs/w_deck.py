"""Deck with sections of a renamed, removed and replaced dataset: what the list and the message say; export text."""
import sys, warnings, numpy as np; warnings.simplefilter('ignore')
exec(open(sys.argv[3]).read().split("full = dict(")[0])
ppt = u.ppt
def tell(step):
    print('%-40s sections %s | summary %r | figure %s' % (step, [ppt.deck_list.item(i).text()[:70].replace('\n', ' / ') for i in range(ppt.deck_list.count())], ppt.deck_summary_label.text()[:260], state('plotting')))
full = dict(az='all', el=[0.], f=[10.], pol=['VV'])
u.choose(**full); u.draw('azimuth_rect'); wait()
u.tab('PPT'); print('add figure', ppt.add_figure_to_deck('plotting')); u.p.pump(); tell('figure added')
print('handover', u.handover()); print('add plots', ppt.add_plots_to_deck()); u.p.pump(); tell('plots added')
u.tab('Plotting'); w.table.item(u.row('One'), 0).setText('Uno'); u.p.pump(); u.tab('PPT'); tell('One renamed')
u.tab('Plotting'); w.table.item(u.row('Uno'), 0).setText('One'); u.p.pump(); u.tab('PPT'); tell('named One again')
u.tab('Plotting'); u.select('One')
names = [n for n in dir(w) if 'remove' in n.lower() and 'dataset' in n.lower() or n.lower() in ('_delete_selected', 'delete_selected_datasets')]; print(names[:12])
for n in ('_remove_selected_datasets', '_delete_selected_datasets', '_remove_dataset_rows'):
    if hasattr(w, n):
        try: getattr(w, n)(); break
        except TypeError as e: print(n, e)
u.p.pump(); print('rows left', [w.table.item(r, 0).text() for r in range(w.table.rowCount())]); u.tab('PPT'); tell('One removed')
u.add('One', mk(3)); u.p.pump(); tell('another One loaded')
print('preview deck', ppt.preview_deck()); u.p.pump(); print('warning label:', ppt.axis_warning_label.text()[:500])
