"""A figure in the deck, then its dataset is removed and a new file of the same name is loaded: what do the list, the warning and the export say?"""
from win import *
import io, shutil
from matplotlib.image import imread
from GRIM_Backend.datasets.grid import RcsGrid
OUT = Path('out_deck2').resolve(); shutil.rmtree(OUT, ignore_errors=True); OUT.mkdir()
az = np.arange(-60., 61, 2); f = np.linspace(8, 12, 5); u = {'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'GHz', 'rcs_log_unit': 'dBsm', 'rcs_linear_quantity': 'sigma_3d'}
def make(level): RcsGrid(az, [0.], f, ['VV'], (level*np.exp(-(az/25)**2)[:, None, None, None]*np.ones((1, 1, 5, 1))).astype(complex), units=u).save(str(OUT/'part.grim')); return OUT/'part.grim'
tabs, ppt = W.main_tabs, W.ppt_workspace
def show(label): tabs.setCurrentIndex([tabs.tabText(i) for i in range(tabs.count())].index(label)); p.pump()
def rows(): return [ppt.deck_list.item(i).text() for i in range(ppt.deck_list.count())]
def draw(): show('Plotting'); pick(0, pols='VV', el=0., f=10.); W._plot_controls_by_tab['plotting']['azimuth_rect'].click(); wait(); return float(np.nanmax(W.plot_ax.lines[0].get_ydata()))
load(make(1.)); print('peak of the first file', draw(), 'dBsm')
show('PPT'); ppt.set_plot_kind('azimuth_rect'); ppt.select_frequencies([10.]); p.pump(); ppt.add_plots_to_deck(); ppt.add_figure_to_deck('plotting'); print(rows())
show('Plotting'); W.table.selectRow(0); p.pump(); W._delete_selected_datasets(); wait(); print('rows after delete', W.table.rowCount())
make(.1); load(OUT/'part.grim'); print('peak of the new file', draw(), 'dBsm'); show('PPT')
print(rows()); ppt.preview_deck(); p.pump(); print(ppt.status_label.text())
# the user does what the message says: section 1 out, added again
[ppt.deck_list.item(i).setSelected(i == 0) for i in range(2)]; ppt.remove_section_button.click(); p.pump()
ppt.set_plot_kind('azimuth_rect'); ppt.select_frequencies([10.]); p.pump(); print(ppt.add_plots_to_deck()); p.pump(); print(rows()); print(ppt.status_label.text())
s = ppt._preview_plan.slides; print([(x.title, x.plots[0].plot.kind, [max(q.y) for q in x.plots[0].plot.series]) for x in s])
folder = OUT/'png'; folder.mkdir(); p.files.append(str(folder)); ppt.export_images_button.click(); p.pump(lambda: not ppt.job_is_running(), what='images', timeout=60); print(ppt.status_label.text()[:200]); print([str(x.relative_to(folder)) for x in sorted(folder.rglob('*.png'))])
done()
