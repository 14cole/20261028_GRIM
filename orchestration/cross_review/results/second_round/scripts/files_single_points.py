"""Build with fasteners and seam. Then other entries (fasteners out, seam's response 10 dB stronger), Build, answer No to replacing. Results and Interference still show the
build; what do "Single points and lines" on the Interference page show, and is it said?"""
from files_kit import *
import files_kit as kit
panel, space = assembly(); kit.panel, kit.space = panel, space
rc, page, dialog = space.response_comparison, space.interference_page, space.interference_inspector
def quiet(): p.pump(lambda: rc._thread is None and dialog._thread is None and not panel.job_is_running(), 60); time.sleep(.05); p.pump(lambda: rc._thread is None and dialog._thread is None, 60)
def texts(w): return [l.text() for l in w.findChildren(QLabel) if l.text() and not l.isHidden()]
def single():
    page.single.click(); quiet()
    t = dialog.table; rows = [[t.item(r, c).text() if t.item(r, c) else '' for c in range(t.columnCount())] for r in range(t.rowCount())]
    return dict(rows=len(rows), kinds=sorted({r[0] for r in rows}), first=rows[:2], total=dialog.total.text(), status=dialog.status.text())
place = vehicle('ex'); build(); quiet(); space.viewer_tabs.setCurrentWidget(page); quiet()
with_all = rcs(panel.output_picker.path()); axes = np.load(panel.output_picker.path(), allow_pickle=False)
az, el, fr = axes['azimuths'], axes['elevations'], axes['frequencies']
parts_only = rcs(place / 'rocket_parts.grim')
strongest = int(np.argmin(np.abs(with_all[:, 0, int(np.argmin(np.abs(fr - 2))), 0]))); rc.choose_angle(float(az[strongest])); quiet(); print('angle', float(az[strongest]))
print('after the build, Interference page:', texts(page)[:14]); print('   on the page:', page.parts['azimuth'], page.parts['rows'] if 'rows' in page.parts else page.parts); print('   level in the file: %.2f dBsm' % (20*np.log10(abs(with_all[strongest,0,int(np.argmin(np.abs(fr-2))),0])*np.sqrt(4*np.pi) if False else 1) )); print('   single points and lines:', single())
check_part('Fastener', False); quiet(); print('Fastener unchecked, nothing built:', told()['title'], '|', told()['bar']); print('   single:', single())
print('Build, answered No:', build('No'), asked and asked[0][1], told()['title'], '|', told()['bar']); quiet()
space.viewer_tabs.setCurrentWidget(page); quiet(); print('   Interference page still:', page.parts['azimuth'], page.parts['rows']); print('   single:', single())
window.resize(1500, 900); p.pump(); space.interference_dialog.grab().save('single.png'); window.grab().save('interference.png')
done()
