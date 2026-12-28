"""PPT tab: report slides, previews, statistics, exports, recipes and the image imprinter."""
from probe_kit import Probe, point_targets
from types import ModuleType, SimpleNamespace as Bag
import json
import pathlib
import pickle
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

import numpy as np

p = Probe('ppt')
# GRIM's own temporary files land here, so anything it leaves behind shows.
temporary = p.work / 'temporary'
temporary.mkdir()
tempfile.tempdir = str(temporary)

from matplotlib.colors import to_rgb
from matplotlib.figure import Figure
from matplotlib.image import imread


# --- A stand-in for PowerPoint ----------------------------------------------------
# Only the two pywin32 modules are replaced, so GRIM's whole export path runs.
# SaveAs writes what the deck holds, and the probe reads the report back from
# the file GRIM publishes.
class Items(list):
    """A COM collection: counted from 1 and read with Item()."""
    Count = property(len)

    def Item(self, index):
        if not 1 <= index <= len(self):
            raise IndexError(f'there is no item {index}')
        return self[index - 1]


class Shape:
    """A text box or a picture. It keeps whatever it is given."""

    def __init__(self, shapes, box, **kept):
        self.__dict__.update(kept, shapes=shapes, box=[float(v) for v in box])
        shapes.append(self)

    def ZOrder(self, command):
        if command == 0:    # bring to front
            self.shapes.remove(self)
            self.shapes.append(self)

    def plain(self):
        if hasattr(self, 'image'):
            return Bag(box=self.box, image=self.image, alt=self.AlternativeText, embedded=self.embedded)
        frame, words = self.TextFrame, self.TextFrame.TextRange
        return Bag(box=self.box, text=words.Text, font=words.Font.Name, image=None,
                   numbers=[words.Font.Size, words.Font.Bold, words.Font.Color.RGB, words.ParagraphFormat.Alignment,
                            frame.MarginLeft, frame.MarginRight, frame.MarginTop, frame.MarginBottom])


class Shapes(Items):
    """The shapes of one slide, from back to front."""

    def __init__(self, titled):
        super().__init__()
        self.heading = self.AddTextbox(1, 40, 20, 640, 30) if titled else None

    @property
    def Title(self):
        if self.heading is None:
            raise RuntimeError('this layout has no title')
        return self.heading

    def AddTextbox(self, orientation, *box):
        font = Bag(Name='template font', Size=30., Bold=0, Color=Bag(RGB=255))
        words = Bag(Text='', Font=font, ParagraphFormat=Bag(Alignment=2))
        return Shape(self, box, TextFrame=Bag(TextRange=words, MarginLeft=7.2, MarginRight=7.2,
                                              MarginTop=3.6, MarginBottom=3.6))

    def AddPicture(self, path, linked, embedded, *box):
        return Shape(self, box, AlternativeText='', embedded=(linked, embedded) == (0, -1), image=imread(path))


class Slide:
    def __init__(self, slides, layout):
        self.slides, self.layout, self.Shapes = slides, layout.Name, Shapes(layout.titled)

    def Delete(self):
        self.slides.remove(self)


class Slides(Items):
    def Add(self, index, layout):
        return self.AddSlide(index, Bag(Name=f'built-in layout {layout}', titled=False))

    def AddSlide(self, index, layout):
        self.insert(index - 1, Slide(self, layout))
        return self[index - 1]


class Deck:
    def __init__(self, office, name, page, designs=(), seeds=0, path=None):
        self.office, self.name, self.Saved, self.path = office, name, 0, path
        self.PageSetup = Bag(SlideWidth=page[0], SlideHeight=page[1])
        self.Designs, self.Slides = Items(designs), Slides()
        for _ in range(seeds):
            self.Slides.Add(1, 'seed')

    def SaveAs(self, path, kind):
        self.office.calls.append(f'SaveAs type {kind}')
        if self.office.fault:
            pathlib.Path(path).write_bytes(b'half a file')
            raise RuntimeError(self.office.fault)
        page = [self.PageSetup.SlideWidth, self.PageSetup.SlideHeight]
        slides = [Bag(layout=s.layout, shapes=[shape.plain() for shape in s.Shapes]) for s in self.Slides]
        pathlib.Path(path).write_bytes(pickle.dumps(Bag(page=page, slides=slides)))
        self.path = pathlib.Path(path)

    def Close(self):
        self.office.calls.append(f'Close {self.name}, Saved={self.Saved}')
        self.office.Presentations.remove(self)


class Presentations(Items):
    def __init__(self, office):
        super().__init__()
        self.office = office

    def Add(self, WithWindow):
        self.office.calls.append(f'Add WithWindow={WithWindow}')
        self.append(Deck(self.office, 'new deck', (720., 540.)))
        return self[-1]

    def Open(self, path, ReadOnly, Untitled, WithWindow):
        path = pathlib.Path(path)
        name = path.name if path == pathlib.Path(ppt.template_edit.text()).resolve() else 'a copy'
        self.office.calls.append(f'Open {name} ReadOnly={ReadOnly} Untitled={Untitled} WithWindow={WithWindow}')
        for deck in self:       # The real one returns a presentation that is open already, whatever the other arguments say.
            if deck.path == path:
                return deck
        self.append(Deck(self.office, name, *read_template(path)))
        return self[-1]


class PowerPoint:
    """One desktop PowerPoint. It notes every call that is not about a single slide."""

    def __init__(self):
        self.calls, self.fault, self.running = [], '', False
        self.Presentations, self.ActiveWindow = Presentations(self), None

    def Quit(self):
        self.calls.append('Quit')

    def install(self):
        """Offer this PowerPoint under the module names GRIM imports."""
        def connect(name):
            if not self.running:
                raise OSError('Operation unavailable')
            return self

        def start(name):
            self.calls.append(f'start {name}')
            self.running = True
            return self

        pythoncom, package, client = map(ModuleType, ('pythoncom', 'win32com', 'win32com.client'))
        pythoncom.CoInitialize = lambda: self.calls.append('CoInitialize')
        pythoncom.CoUninitialize = lambda: self.calls.append('CoUninitialize')
        client.GetActiveObject, client.DispatchEx, package.client = connect, start, client
        sys.modules.update({'pythoncom': pythoncom, 'win32com': package, 'win32com.client': client})


class Windows:
    """The sys module as GRIM's two PowerPoint files would see it on Windows."""
    platform = 'win32'

    def __getattr__(self, name):
        return getattr(sys, name)


def read_template(path):
    """Page size in points, designs with their layouts, and the number of slides in a .pptx file."""
    def tags(root, name):
        return [e for e in root.iter() if e.tag.endswith('}' + name)]
    with zipfile.ZipFile(path) as archive:
        parts = {name: ET.fromstring(archive.read(name)) for name in sorted(archive.namelist())
                 if re.fullmatch(r'ppt/(presentation|theme/theme1|slide(Master|Layout)s/\w+)\.xml', name)}
    whole = parts['ppt/presentation.xml']
    size = tags(whole, 'sldSz')[0]
    layouts = Items(Bag(Name=tags(root, 'cSld')[0].get('name'), titled=bool(tags(root, 'ph')))
                    for name, root in parts.items() if 'slideLayouts' in name)
    master = Bag(Name=tags(parts['ppt/slideMasters/slideMaster1.xml'], 'cSld')[0].get('name'), CustomLayouts=layouts)
    design = Bag(Name=parts['ppt/theme/theme1.xml'].get('name'), SlideMaster=master)
    return (int(size.get('cx')) / 12700, int(size.get('cy')) / 12700), [design], len(tags(whole, 'sldId'))


def team_template(path, *layouts):
    """GRIM's template with 10 x 5.625 in pages, other layout names and a title placeholder on the second layout."""
    title = b'<p:sp><p:nvSpPr><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr></p:sp></p:spTree>'
    with zipfile.ZipFile(ppt.template_edit.text()) as old, zipfile.ZipFile(path, 'w') as new:
        for name in old.namelist():
            text = old.read(name).replace(b'cx="12192000" cy="6858000"', b'cx="9144000" cy="5143500"')
            for old_name, new_name in zip((b'"GRIM Azimuth 3x2"', b'"GRIM Frequency Sweep"'), layouts):
                text = text.replace(old_name, f'"{new_name}"'.encode())
            if name.endswith('slideLayout2.xml'):
                text = text.replace(b'</p:spTree>', title)
            new.writestr(name, text)


office = PowerPoint()
office.install()

# --- Datasets and their exact values ------------------------------------------------
C = 299792458.
exact = {}


def dataset(name, az, el, f, pols, field=None, power=None, ke=False, radians=False):
    """Save a file for the interface to load and keep its linear power, in degrees and GHz, as truth."""
    from GRIM_Backend.datasets.grid import RcsGrid
    axes, units = (az, el, f), {'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'GHz'}
    if radians:
        axes, units = (np.radians(az), np.radians(el), f * 1e3), {'azimuth': 'rad', 'elevation': 'rad', 'frequency': 'MHz'}
    if ke:
        units.update(rcs_log_unit='dBke', rcs_linear_quantity='sigma_2d')
    values = {'rcs': field} if power is None else {'rcs_power': power}
    RcsGrid(*axes, pols, units=units, **values).save(str(p.work / f'{name}.grim'))
    exact[name] = Bag(az=az, el=el, f=f, pols=pols, ke=ke, field=field,
                      power=np.abs(field) ** 2 if power is None else power)


def at(axis, wanted):
    """Positions of exact stored coordinates."""
    return [int(np.flatnonzero(np.isclose(axis, w))[0]) for w in np.atleast_1d(wanted)]


def power(name, az, el, f, pol):
    """Exact linear power on a cut. Axes of one value are dropped."""
    d = exact[name]
    return d.power[np.ix_(at(d.az, az), at(d.el, el), at(d.f, f), [d.pols.index(pol)])].squeeze()


def level(name, linear, f):
    """Linear power in the file's own log unit: dBsm, or dBke for 2-D data."""
    scale = 2 * np.pi * np.asarray(f) * 1e9 / C if exact[name].ke else 1
    with np.errstate(divide='ignore'):
        return 10 * np.log10(linear * scale)


def cut(name, az, el, f, pol='HH'):
    return level(name, power(name, az, el, f, pol), f)


def turn(name, f, both=False):
    """Azimuths and powers of a full cut. The end of a circle is its start again: left out, or kept as a second look."""
    az = np.sort(exact[name].az)
    found = power(name, az, 5, f, 'HH').copy()
    if np.ptp(az) == 360 and not both:
        found[-1] = np.nan
    return az, found


def percentile(powers, q, interpolate=False):
    """Percentile of the valid powers. A whole-number q keeps the nearest rank free of rounding."""
    v = np.sort(powers[np.isfinite(powers)])
    if interpolate:
        low, part = divmod(q * (len(v) - 1), 100)
        return v[low] + (v[min(low + 1, len(v) - 1)] - v[low]) * part / 100
    return v[max(-(-q * len(v) // 100), 1) - 1]


def middle(powers):
    """Median: the mean of the two middle powers when their number is even."""
    v = np.sort(powers)
    return (v[(len(v) - 1) // 2] + v[len(v) // 2]) / 2


def sectors(az, powers, width, statistic):
    """A statistic in equal sectors from the lowest azimuth up. The last sector includes its far edge, unless a circle ends there."""
    edges = [*np.arange(az[0], az[-1], width), az[-1]]
    if np.ptp(az) == 360:
        az = np.where(az == az[-1], az[0], az)
    found = []
    for i, (low, high) in enumerate(zip(edges, edges[1:])):
        inside = (az >= low) & ((az <= high) if i == len(edges) - 2 else (az < high)) & np.isfinite(powers)
        found.append(statistic(powers[inside]) if inside.any() else np.nan)
    return np.array(found)


# --- Recording ----------------------------------------------------------------------
drawn = []      # what Matplotlib drew in each plot picture since the list was last cleared


def watch_drawing():
    """Note the axes of every plot GRIM renders to a file, as they stand after drawing."""
    save = Figure.savefig

    def savefig(figure, *rest, **named):
        save(figure, *rest, **named)
        for axes in figure.axes:
            polar, legend = axes.name == 'polar', axes.get_legend()
            title_top = axes.title.get_window_extent().y1
            drawn.append(Bag(
                polar=polar, frame=axes.get_position().bounds, limits=[*axes.get_xlim(), *axes.get_ylim()],
                headroom=72 * (figure.bbox.height - title_top) / figure.dpi,      # points above the title
                turn=[axes.get_theta_offset(), axes.get_theta_direction()] if polar else [],
                ticks=[' '.join(t.get_text() for t in labels) for labels in (axes.get_xticklabels(), axes.get_yticklabels())],
                lines=[f'{line.get_color()} {line.get_linestyle()} {line.get_linewidth():g} {line.get_drawstyle()} '
                       f'{line.get_marker()}' for line in axes.lines],
                colors=[to_rgb(line.get_color()) for line in axes.lines],
                words=[axes.get_title(), axes.get_xlabel(), axes.get_ylabel(), *(t.get_text() for t in figure.texts)],
                legend=[t.get_text() for t in legend.get_texts()] if legend else []))
    Figure.savefig = savefig


def distinct(values):
    """Each different value once, in order."""
    return ' / '.join(dict.fromkeys(str(v) for v in values))


def rows(values):
    """Rows of one length as a table, others end to end."""
    values = [np.asarray(v, float) for v in values]
    return np.array(values) if len({len(v) for v in values}) == 1 else np.concatenate(values)


def coarse(image, block=8):
    """A picture averaged over small blocks: every line counts, little is stored."""
    high, wide = (n // block for n in image.shape[:2])
    cells = image[:high * block, :wide * block].reshape(high, block, wide, block, -1)
    return cells.mean((1, 3)).astype(np.float32)


def matches(name, got, want, tolerance=1e-9):
    """Check numbers against truth, with gaps and infinities in the same places."""
    got, want = np.asarray(got, float), np.asarray(want, float)
    if got.shape != want.shape:
        return p.check(name, False, f'{got.shape} values where {want.shape} are expected')
    good = np.isclose(got, want, rtol=0, atol=tolerance, equal_nan=True)
    first = np.argmin(good)
    p.check(name, good.all(), f'{good.size} values' if good.all() else
            f'{np.count_nonzero(~good)} of {good.size} differ, first {got.flat[first]} for {want.flat[first]}')


def record_axes(name):
    p.value(f'{name}: drawn axes', [[*d.frame, *d.limits, *d.turn, d.headroom] for d in drawn])


def record_drawn(name):
    """What the plot pictures show: ticks, line styles and words."""
    p.text(f'{name}: drawn ticks', distinct(' | '.join(d.ticks) for d in drawn))
    p.text(f'{name}: drawn lines', distinct(line for d in drawn for line in d.lines))
    p.text(f'{name}: drawn legend', distinct(' + '.join(d.legend) for d in drawn))
    p.text(f'{name}: drawn words', distinct(word for d in drawn for word in d.words))


def inked(image, plot, line, x, y):
    """Share of samples that have ink of one line's color at the place the probe expects them."""
    left, bottom, wide, high = plot.frame
    x0, x1, y0, y1 = plot.limits
    if plot.polar:      # north up, clockwise, on a circle that fills the frame
        radius, angle = (y - y0) / (y1 - y0) / 2, np.radians(x)
        across, up = .5 + radius * np.sin(angle), .5 + radius * np.cos(angle)
    else:
        across, up = (x - x0) / (x1 - x0), (y - y0) / (y1 - y0)
    column = np.round((left + wide * across) * image.shape[1]).astype(int)
    row = np.round((1 - bottom - high * up) * image.shape[0]).astype(int)
    near = np.abs(image[..., :3] - plot.colors[line]).max(-1) < .2
    return np.mean([near[r - 2:r + 3, c - 2:c + 3].any() for r, c in zip(row, column)])


# --- Driving the tab ------------------------------------------------------------------
def click(button):
    if not button.isEnabled():
        raise RuntimeError(f'the button "{button.text()}" is disabled')
    button.click()
    p.pump()


def pick(combo, value):
    """Choose an entry by its value. A missing or grayed-out entry is an error."""
    index = [combo.itemData(i) for i in range(combo.count())].index(value)
    if not combo.model().item(index).isEnabled():
        raise RuntimeError(f'{value} is grayed out')
    combo.setCurrentIndex(index)
    p.pump()


def entries(items, checked=False):
    """Texts of a list, or only of its checked entries."""
    found = [items.item(i) for i in range(items.count())]
    return [i.text() for i in found if not checked or i.checkState() == Qt.CheckState.Checked]


def set_boxes(items, wanted):
    """Check exactly these entries, one after the other as a user does."""
    for i in range(items.count()):
        state = Qt.CheckState.Checked if items.item(i).text() in wanted else Qt.CheckState.Unchecked
        items.item(i).setCheckState(state)
    p.pump()


def show_tab(label):
    tabs.setCurrentIndex([tabs.tabText(i) for i in range(tabs.count())].index(label))
    p.pump()


def set_up(names, kind, pol='HH', el=5., f=(9.,), az=None):
    """Start a report: choose datasets, plot type and cuts."""
    click(ppt.no_datasets_button)
    set_boxes(ppt.dataset_list, names)
    ppt.set_plot_kind(kind)
    pick(ppt.polarization_combo, pol)
    if kind != 'elevation':
        pick(ppt.elevation_combo, el)
    if kind == 'frequency':
        pick(ppt.frequency_azimuth_mode_combo, 'exact')
    if az is not None:
        pick(ppt.azimuth_combo, az)
    ppt.select_frequencies(f)


def band(low, high, q, interpolate=False):
    """Sweep frequency with a percentile over an azimuth band. A falling pair crosses the seam."""
    pick(ppt.frequency_azimuth_mode_combo, 'band')
    ppt.azimuth_band_min_spin.setValue(low)
    ppt.azimuth_band_max_spin.setValue(high)
    ppt.azimuth_percentile_spin.setValue(q)
    ppt.azimuth_interpolate_check.setChecked(interpolate)
    p.pump()


def fix(direction, low, high, step):
    """Set one axis to fixed limits."""
    pick({'x': ppt.x_scale_mode_combo, 'y': ppt.scale_mode_combo}[direction], 'fixed')
    for part, number in (('min', low), ('max', high), ('step', step)):
        getattr(ppt, f'{direction}_{part}_spin').setValue(number)
    p.pump()


def automatic_axes():
    pick(ppt.x_scale_mode_combo, 'automatic')
    pick(ppt.scale_mode_combo, 'shared_auto')


def settings():
    """The report settings as the tab shows them."""
    cuts = [combo.currentText() for combo in (ppt.plot_type_combo, ppt.elevation_combo, ppt.azimuth_combo, ppt.polarization_combo,
                                              ppt.frequency_azimuth_mode_combo)]
    ends = f'{ppt.azimuth_band_min_spin.value():g} to {ppt.azimuth_band_max_spin.value():g}'
    return ' | '.join([' + '.join(entries(ppt.dataset_list, checked=True)), *cuts, ends, *entries(ppt.frequency_list, checked=True)])


def axis_settings():
    return [getattr(ppt, f'{direction}_{part}_spin').value() for direction in 'xy' for part in ('min', 'max', 'step')]


def preview(name, pictures=False):
    """Build the preview and record what the report says. Returns the panels of all slides."""
    drawn.clear()
    click(ppt.build_preview_button)
    p.text(f'{name}: status', ppt.status_label.text())
    if not ppt._preview_is_current:
        raise RuntimeError(f'no preview: {ppt.status_label.text()}')
    slides = ppt.preview_plan.slides
    panels = [spot.plot for slide in slides for spot in slide.plots]
    p.text(f'{name}: slides', distinct(f'{slide.title} [{" + ".join(e.label for e in slide.master_legend)}]' for slide in slides))
    p.text(f'{name}: panels', distinct(plot.title for plot in panels))
    p.text(f'{name}: labels', distinct(f'{plot.x_label} | {plot.y_label} | {plot.note}' for plot in panels))
    p.value(f'{name}: axes', [[*(plot.x_limits or (np.nan, np.nan)), plot.x_tick_step or np.nan,
                               *plot.y_limits, plot.y_tick_step or np.nan] for plot in panels])
    record_axes(name)
    for i, dataset_name in enumerate(entries(ppt.dataset_list, checked=True)):
        p.value(f'{name}: {dataset_name} x', rows(plot.series[i].x for plot in panels))
        p.value(f'{name}: {dataset_name} levels', levels(panels, i))
    if pictures:
        record_drawn(name)
        record_slide(name)
    return panels


def levels(panels, series=0):
    return rows(plot.series[series].y for plot in panels)


def record_slide(name):
    """The slide on screen: where its pictures lie and what they look like."""
    figure = ppt.preview_canvas.figure
    shown = [axes for axes in figure.axes if axes.images]
    images = [np.asarray(axes.images[0].get_array()) for axes in shown]
    p.value(f'{name}: places on the page', [axes.get_position().bounds for axes in shown])
    p.value(f'{name}: pictures', [coarse(i) for i in images if i.shape == images[0].shape])
    p.text(f'{name}: page', ppt.page_label.text() + ' | ' + distinct(t.get_text() for t in figure.texts))
    if images[-1].shape != images[0].shape:
        p.value(f'{name}: legend', coarse(images[-1]))


def refused(name):
    """Record why no preview can be built. Export must be blocked."""
    click(ppt.build_preview_button)
    p.text(f'{name}: refused', ppt.status_label.text())
    p.check(f'{name}: no export without a preview',
            not (ppt._preview_is_current or ppt.export_button.isEnabled() or ppt.export_images_button.isEnabled()))


# --- Exporting --------------------------------------------------------------------------
reports = p.work / 'reports'
reports.mkdir()


def finish_job(name):
    p.pump(lambda: not ppt.job_is_running(), what='the export')
    p.text(f'{name}: status', re.sub(r'\d{8}-\d{6}', 'DATE-TIME', ppt.status_label.text()))


def export(name, path, meanwhile=None):
    """Export to PowerPoint and read the published report back from its file."""
    office.calls.clear()
    drawn.clear()
    users = list(office.Presentations)
    ppt.output_edit.setText(str(path))
    click(ppt.export_button)
    if meanwhile:
        meanwhile()
    finish_job(name)
    p.text(f'{name}: PowerPoint calls', ' > '.join(office.calls))
    p.check(f'{name}: PowerPoint and its open decks are left alone', 'Quit' not in office.calls
            and list(office.Presentations) == users
            and office.calls.count('CoInitialize') == office.calls.count('CoUninitialize'))
    p.check(f'{name}: no temporary files are left', all(item.suffix == '.pptx' and item.name[0] != '.' for item in reports.iterdir())
            and len(list(temporary.iterdir())) == 1, sorted(item.name for item in reports.iterdir()))
    return pickle.loads(path.read_bytes()) if path.is_file() else None


def record_deck(name, deck):
    """Every text and picture of a published report. Returns plots, legends and texts."""
    shapes = [shape for slide in deck.slides for shape in slide.shapes]
    pictures, texts = [s for s in shapes if s.image is not None], [s for s in shapes if s.image is None]
    p.value(f'{name}: page and slides', [*deck.page, len(deck.slides)])
    p.value(f'{name}: picture boxes', [s.box for s in pictures])
    p.value(f'{name}: text boxes', [s.box + s.numbers for s in texts])
    p.text(f'{name}: texts', ' / '.join(f'{s.text} ({s.font})' for s in texts))
    p.text(f'{name}: picture descriptions', distinct(s.alt for s in pictures))
    p.text(f'{name}: layouts', distinct(slide.layout for slide in deck.slides))
    p.check(f'{name}: pictures are embedded at 160 dots per inch', all(
        s.embedded and np.allclose(s.image.shape[:2], np.array([s.box[3], s.box[2]]) / deck.page[0] * 160 * 40 / 3, atol=1)
        for s in pictures))
    return ([s for s in pictures if not s.alt.startswith('Dataset legend')],
            [s for s in pictures if s.alt.startswith('Dataset legend')], texts)


def check_powerpoint(name):
    office.calls.clear()
    click(ppt.check_presentation_button)
    finish_job(name)
    p.text(f'{name}: PowerPoint calls', ' > '.join(office.calls))


# --- The report datasets ---------------------------------------------------------------
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QPushButton

with p.step('make and load the datasets'):
    f = np.arange(8, 11.6, .5)
    az, el = np.arange(-180, 181, 5.), np.array([-5., 0., 5., 10.])
    dataset('baseline', az, el, f, ['VV', 'HH'], point_targets(az, el, f))
    # Stored backward, twice as fine, on other frequencies and with a third polarization.
    fine, other, pols = np.arange(180, -181, -2.5), np.array([8, 8.5, 9.5, 10, 10.5, 11, 11.5, 12]), ['HH', 'VV', 'VH']
    dataset('coated', fine, np.array([0., 5.]), other, pols, .5 * point_targets(fine, [0., 5.], other, pols))
    # A power-only turn from 0 to 360 deg that ends higher than it began, with missing and zero directions.
    circle, few = np.arange(0, 361, 5.), np.array([0., 5.])
    measured = np.abs(point_targets(circle, few, f)) ** 2
    measured[circle == 360] *= 4
    measured[(circle == 100) | (circle >= 120) & (circle < 150)] = np.nan
    measured[(circle == 200) | (circle >= 240) & (circle < 270)] = 0
    dataset('turntable', circle, few, f, ['VV', 'HH'], power=measured)
    dataset('strip', az, few, f, ['VV', 'HH'], .3 * point_targets(az, few, f), ke=True)
    dataset('radian', az, el, f, ['VV', 'HH'], point_targets(az, el, f), radians=True)
    # Denser around the nose, with one field that is zero but for rounding.
    uneven = np.r_[-90:-30:10., -30:30, 30:91:10]
    field = point_targets(uneven, few, f)
    field[uneven == -60] = 1e-15
    dataset('uneven', uneven, few, f, ['VV', 'HH'], field)
    many = 8 + np.arange(62) / 10
    dataset('dense', np.array([0., 10.]), np.array([5.]), many, ['HH'], point_targets([0., 10.], [5.], many, ['HH']))

    window = p.window()
    ppt, tabs = window.ppt_workspace, window.main_tabs
    from GRIM_Backend.reports import image_imprinter, report
    watch_drawing()
    window._handle_files_dropped([str(p.work / f'{name}.grim') for name in exact])
    p.pump(lambda: window.table.rowCount() == len(exact), what='the datasets to load')

CONTROLS = ('elevation_combo', 'polarization_combo', 'azimuth_combo', 'frequency_azimuth_mode_combo', 'azimuth_band_min_spin',
            'azimuth_percentile_spin', 'azimuth_interpolate_check', 'sector_statistic_combo', 'sector_width_spin',
            'sector_percentile_spin', 'frequency_list', 'x_min_spin', 'scale_mode_combo', 'y_min_spin')

with p.step('open the tab'):
    show_tab('PPT')
    p.text('open: datasets', ' / '.join(entries(ppt.dataset_list)) + ' | ' + ppt.dataset_summary_label.text())
    p.text('open: plot types', ' / '.join(ppt.plot_type_combo.itemText(i) for i in range(ppt.plot_type_combo.count())))
    refused('datasets in different units')
    click(ppt.no_datasets_button)
    refused('no dataset')
    # Main starts with six frequencies and drops 9 GHz without a word once coated, which has none, is checked.
    set_boxes(ppt.dataset_list, ['baseline', 'coated'])
    p.text('open: first choices', settings())
    p.text('open: labels', ' | '.join([ppt.dataset_summary_label.text(), ppt.deck_title_edit.text(),
                                       pathlib.Path(ppt.template_edit.text()).name]))
    p.text('open: shared cuts', ' | '.join(
        [distinct(combo.itemText(i) for i in range(combo.count())) for combo in (ppt.elevation_combo, ppt.polarization_combo)]
        + entries(ppt.frequency_list)))
    p.value('open: shared azimuths', [ppt.azimuth_combo.itemData(i) for i in range(ppt.azimuth_combo.count())])
    set_boxes(ppt.frequency_list, ['8.5 GHz', '11 GHz'])
    p.value('open: checked frequencies', ppt.selected_frequencies())
    for i in range(ppt.plot_type_combo.count()):
        ppt.plot_type_combo.setCurrentIndex(i)
        p.pump()
        p.text(f'controls for {ppt.plot_type_combo.currentText()}', ' '.join(
            name for name in CONTROLS if getattr(ppt, name).isVisibleTo(ppt) and getattr(ppt, name).isEnabled()))
    window.table.clearSelection()
    window.table.selectRow(3)
    click(ppt.use_selected_button)
    p.text('open: use main selection', ' / '.join(entries(ppt.dataset_list, checked=True)))

# --- Cuts, sweeps and statistics ----------------------------------------------------------
SHARED = [8, 8.5, 9.5, 10, 10.5, 11, 11.5]      # GHz, in both baseline and coated

with p.step('azimuth cuts'):
    set_up(['baseline', 'coated'], 'azimuth_rect', 'VV and HH', f=SHARED)
    panels = preview('azimuth cuts', pictures=True)
    for i, name in enumerate(['baseline', 'coated']):
        matches(f'azimuth cuts: exact levels of {name}', levels(panels, i),
                [cut(name, np.sort(exact[name].az), 5, f, pol) for pol in ('VV', 'HH') for f in SHARED])
    everything, (low, high) = np.concatenate([levels(panels, i).ravel() for i in (0, 1)]), panels[0].y_limits
    p.check('azimuth cuts: one scale in steps of 5 dB holds every sample', len({plot.y_limits for plot in panels}) == 1
            and low < everything.min() and everything.max() < high and low % 5 == high % 5 == 0, (low, high))
    while ppt.next_slide_button.isEnabled():
        click(ppt.next_slide_button)
        record_slide(f'azimuth cuts, slide {ppt._current_slide_index + 1}')
    click(ppt.previous_slide_button)
    p.text('azimuth cuts: page after Previous', ppt.page_label.text())

with p.step('polar cuts'):
    # The slide legend covers the first 13 points of the top row, and main starts polar titles higher than that.
    set_up(['turntable'], 'azimuth_polar', f=[9.])
    preview('polar turntable', pictures=True)
    set_up(['baseline'], 'azimuth_polar', f=[9., 10.])
    matches('polar cuts: exact levels', levels(preview('polar cuts')), [cut('baseline', az, 5, f) for f in (9, 10)])

with p.step('elevation cuts'):
    set_up(['baseline', 'coated'], 'elevation', 'VV', f=[8., 10.], az=45.)
    panels = preview('elevation cuts', pictures=True)
    for i, name in enumerate(['baseline', 'coated']):
        matches(f'elevation cuts: exact levels of {name}', levels(panels, i),
                [cut(name, 45, exact[name].el, f, 'VV') for f in (8, 10)])

with p.step('cuts in radians and MHz'):
    set_up(['radian'], 'azimuth_rect', el=np.radians(5), f=[9000.])
    panels = preview('radian cuts')
    matches('radian cuts: degrees on the axis', panels[0].series[0].x, az)
    matches('radian cuts: exact levels', levels(panels), [cut('radian', az, 5, 9)])


def check_band(name, dataset_name, panels, directions, q, interpolate=False, series=0):
    f = np.sort(exact[dataset_name].f)
    want = [percentile(power(dataset_name, directions, 5, v, 'HH'), q, interpolate) for v in f]
    matches(f'{name}: exact percentile of {dataset_name}', levels(panels, series), [level(dataset_name, np.array(want), f)])
    p.check(f'{name}: every direction of {dataset_name} counts once', f'({len(directions)} common samples' in panels[0].title,
            panels[0].title)


with p.step('frequency sweeps'):
    set_up(['baseline', 'coated'], 'frequency', 'VV and HH', az=45.)
    panels = preview('frequency sweep', pictures=True)
    for i, name in enumerate(['baseline', 'coated']):
        matches(f'frequency sweep: exact levels of {name}', levels(panels, i),
                [cut(name, 45, 5, exact[name].f, pol) for pol in ('VV', 'HH')])
    pick(ppt.polarization_combo, 'HH')
    nose = np.arange(-60, 61, 5)
    band(-60, 60, 90)
    panels = preview('band P90')
    check_band('band P90', 'baseline', panels, nose, 90)
    check_band('band P90', 'coated', panels, nose, 90, series=1)
    band(170, -170, 50)
    check_band('tail band P50', 'baseline', preview('tail band P50'), [170, 175, 180, -175, -170], 50)
    band(-60, 60, 35, interpolate=True)
    check_band('band P35 interpolated', 'baseline', preview('band P35 interpolated'), nose, 35, interpolate=True)
    # 28 % of 25 samples is exactly the 7th. Main takes the 8th, because .28 * 25 rounds up.
    band(-60, 60, 28)
    preview('band P28')
    set_up(['turntable'], 'frequency')
    band(350, 10, 50)
    # The turn was measured at 0 and at 360 deg. The look stored first counts, as in Plotting.
    check_band('band over north', 'turntable', preview('band over north'), [350, 355, 0, 5, 10], 50)
    band(240, 265, 50)
    refused('band without any power')
    band(240, 240, 50)
    refused('band of one angle')


def check_shares(name, plot, found, below=False):
    """Read the drawn steps just beside every level and count the samples above (or below) there."""
    line, found = plot.series[0], found[~np.isnan(found)]
    finite = np.unique(found[np.isfinite(found)])
    ask = np.sort(np.r_[finite - 1e-6, finite + 1e-6])
    if below:       # each step holds from its level to the right
        shown = np.array(line.y)[np.searchsorted(line.x, ask, side='right') - 1]
        want = [100 * np.mean(found <= a) for a in ask]
    else:           # each step holds from its level to the left
        shown = np.array(line.y)[np.searchsorted(line.x, ask, side='left')]
        want = [100 * np.mean(found >= a) for a in ask]
    matches(name, shown, want)


with p.step('exceedance'):
    set_up(['turntable'], 'exceedance', f=[9., 10.])
    for plot, f in zip(preview('exceedance', pictures=True), (9, 10)):
        check_shares(f'exceedance: exact shares at {f} GHz', plot, level('turntable', turn('turntable', f)[1], f))
    # One covers -180 to 180 and the other 0 to 360. Main compares 0 to 180 only and does not say so.
    set_up(['baseline', 'turntable'], 'exceedance')
    preview('exceedance of two turns')
    # Main warns that 1 of 75 samples is clipped, because the shares add up to a little over 100 %.
    set_up(['uneven'], 'exceedance')
    check_shares('exceedance, uneven angles: each stored angle has the same weight', preview('exceedance, uneven angles')[0],
                 level('uneven', turn('uneven', 9)[1], 9))


def sector_levels(panels, series=0):
    return [plot.series[series].y[::3] for plot in panels]


with p.step('sector statistics'):
    set_up(['turntable'], 'sector_stats', f=[9., 10.])
    ppt.sector_percentile_spin.setValue(75)
    for statistic, function in {'mean': np.mean, 'median': middle, 'max': np.max, 'percentile': lambda v: percentile(v, 75)}.items():
        pick(ppt.sector_statistic_combo, statistic)
        matches(f'sector {statistic}: exact levels', sector_levels(preview(f'sector {statistic}', pictures=statistic == 'mean')),
                [level('turntable', sectors(*turn('turntable', f, both=statistic == 'max'), 30, function), f) for f in (9, 10)])
    pick(ppt.sector_statistic_combo, 'mean')
    # Main puts a direction on a sector edge into the sector below when its radians do not turn back into whole degrees.
    set_up(['radian'], 'sector_stats', el=np.radians(5), f=[9000.])
    preview('radian sectors')
    set_up(['strip', 'baseline'], 'sector_stats')
    ppt.sector_width_spin.setValue(50)
    panels = preview('sectors of 50 deg, mixed units')
    for i, name in enumerate(['baseline', 'strip']):
        matches(f'sectors of 50 deg: exact mean of {name}', sector_levels(panels, i),
                [level(name, sectors(*turn(name, 9), 50, np.mean), 9)])
    ppt.sector_width_spin.setValue(30)

with p.step('2-D widths'):
    set_up(['strip'], 'azimuth_rect', 'VV', f=[8., 11.])
    matches('2-D cuts: exact levels in dBke', levels(preview('2-D cuts')), [cut('strip', az, 5, f, 'VV') for f in (8, 11)])
    set_up(['strip', 'baseline'], 'frequency', az=0.)
    matches('2-D and 3-D sweep: dBke at each frequency', levels(preview('2-D and 3-D sweep'), 1),
            [cut('strip', 0, 5, exact['strip'].f)])

with p.step('datasets changed after choosing cuts'):
    # Only baseline has 10 deg elevation and 9 GHz. Main moves on to another elevation without a word and does not come back.
    for kind, name in (('azimuth_rect', 'cut'), ('frequency', 'band')):
        set_up(['baseline'], kind, el=10., f=[9., 10.])
        if kind == 'frequency':
            band(-60, 60, 90)
        set_boxes(ppt.dataset_list, ['baseline', 'coated'])
        p.text(f'{name}, dataset added: settings', settings())
        preview(f'{name}, dataset added')
        set_boxes(ppt.dataset_list, ['baseline'])
        p.text(f'{name}, dataset taken away: settings', settings())

# --- Axes, legends, styles and limits --------------------------------------------------------
with p.step('axes'):
    # Main stretches the scale to -300 dBsm for one field at rounding level.
    set_up(['uneven'], 'azimuth_rect')
    low, high = preview('automatic scale with a zero field')[0].y_limits
    found = np.sort(cut('uneven', uneven, 5, 9))
    p.check('automatic scale with a zero field: all other samples are inside', found[0] < -290 and low < found[1] and found[-1] < high,
            (low, high))
    set_up(['baseline'], 'azimuth_rect')
    fix('x', -90, 90, 30)
    fix('y', -20, 5, 2.5)
    preview('fixed axes', pictures=True)
    found = cut('baseline', az, 5, 9)
    for label, outside in (('horizontal', np.abs(az) > 90), ('vertical', (found < -20) | (found > 5))):
        warning = f'Fixed {label}-axis limits clip {outside.sum()} of {outside.size} plotted samples ({outside.mean():.1%}).'
        p.check(f'fixed axes: the {label} warning counts the samples outside', warning in ppt.axis_warning_label.text(),
                ppt.axis_warning_label.text())
    click(ppt.x_data_bounds_button)
    click(ppt.y_data_bounds_button)
    p.value('data bounds: settings', axis_settings())
    preview('data bounds')
    fix('x', -180, 180, 5)
    preview('73 ticks')
    fix('x', 30, 30, 5)
    refused('empty axis')
    fix('x', -180, 180, .1)
    refused('3601 ticks')
    ppt.set_plot_kind('azimuth_polar')
    fix('x', -200, 200, 45)
    refused('polar axis beyond a full turn')
    fix('x', -90, 45, 15)
    preview('polar sector', pictures=True)
    automatic_axes()
    set_up(['turntable'], 'exceedance')
    fix('x', -60, 20, 10)
    preview('exceedance on a fixed axis')
    click(ppt.x_data_bounds_button)
    p.value('exceedance data bounds: settings', axis_settings()[:3])
    pick(ppt.x_scale_mode_combo, 'automatic')

with p.step('legends, styles and order'):
    set_up(['baseline', 'coated'], 'azimuth_rect', f=[10.])
    ppt.global_line_width_spin.setValue(2.5)
    pick(ppt.global_line_style_combo, '--')
    ppt.series_dataset_combo.setCurrentText('coated')
    ppt.series_line_width_spin.setValue(4)
    pick(ppt.series_line_style_combo, ':')
    ppt.dataset_list.move_rows_to_insertion([1], 0)
    ppt.dataset_list.order_changed.emit()
    pick(ppt.legend_mode_combo, 'per_plot')
    ppt.deck_title_edit.setText('Coating trade')
    matches('own styles: the first curve is coated', levels(preview('own styles, coated first', pictures=True)),
            [cut('coated', np.sort(fine), 5, 10)])
    click(ppt.reset_series_style_button)
    pick(ppt.legend_mode_combo, 'none')
    ppt.deck_title_edit.clear()
    preview('no own style, legend or title', pictures=True)
    ppt.dataset_list.move_rows_to_insertion([0], 2)
    ppt.dataset_list.order_changed.emit()
    p.text('order after moving back', ' / '.join(entries(ppt.dataset_list)))
    ppt.global_line_width_spin.setValue(1.5)
    pick(ppt.global_line_style_combo, '-')
    pick(ppt.legend_mode_combo, 'master')
    ppt.deck_title_edit.setText('RCS Report')

with p.step('number of frequencies'):
    set_up(['dense'], 'azimuth_rect', f=[])
    refused('no frequency')
    click(ppt.all_frequencies_button)
    p.text('first 60: message', ppt.status_label.text())
    preview('first 60')
    p.value('first 60: checked', ppt.selected_frequencies())
    p.value('first 60: slides', len(ppt.preview_plan.slides))
    ppt.select_frequencies(many)
    refused('62 frequencies')
    click(ppt.no_frequencies_button)
    p.value('no frequencies: checked', len(ppt.selected_frequencies()))

# --- PowerPoint and PNG export ------------------------------------------------------------------
with p.step('without PowerPoint'):
    set_up(['baseline'], 'azimuth_rect')
    click(ppt.build_preview_button)
    check_powerpoint('check on this machine')
    export('export on this machine', reports / 'never.pptx')
    report.sys = image_imprinter.sys = Windows()
    report.pythoncom, module = None, report.pythoncom
    problem = getattr(report, 'pywin32_problem', None)      # the reason, from UPD-157 on
    report.pywin32_problem = 'pywin32 is not installed. Run: python -m pip install pywin32'
    export('export without pywin32', reports / 'never.pptx')
    report.pythoncom, report.pywin32_problem = module, problem


def try_to_leave():
    p.check('report: settings are locked during the export', not (ppt.controls_content.isEnabled() or ppt.export_button.isEnabled()))
    window.close()
    p.check('report: GRIM stays open during the export', window.isVisible() and ppt.job_is_running())


with p.step('PowerPoint report'):
    check_powerpoint('check with PowerPoint')
    set_up(['baseline', 'coated'], 'azimuth_rect', f=SHARED)
    click(ppt.build_preview_button)
    page, *frames = [axes.get_position().bounds for axes in ppt.preview_canvas.figure.axes]
    heading = ppt.preview_canvas.figure.texts[0]
    # Main stretches the page to fill the pane, so a polar circle looks oval until it is exported.
    pane = ppt.preview_canvas
    p.value('report: the preview page has the shape of the slide', abs(pane.width() / pane.height() - 16 / 9) < .02)
    p.files.append(reports / 'cuts')
    click(ppt.output_edit.parent().findChild(QPushButton))
    p.text('report: chosen file', ppt.output_edit.text())
    deck = export('report', reports / 'cuts.pptx', try_to_leave)
    plots, legends, titles = record_deck('report', deck)
    p.value('report: pictures', [coarse(s.image, 16) for s in plots])
    p.value('report: legend picture', coarse(legends[0].image))
    # Positions in inches as GRIM's manual gives them.
    matches('report: titles where the manual puts them', [s.box for s in titles], 72 * np.array([[.76, .42, 11.82, .36]] * 2), 1e-6)
    matches('report: plots start where the manual puts them', plots[0].box[:2], [.47 * 72, 1.09 * 72], 1e-6)
    matches('report: legends where the manual puts them', [s.box[:2] for s in legends], [[.76 * 72, 1.05 * 72]] * 2, 1e-6)
    p.check('report: the seventh frequency opens a new slide at the first position',
            [len(slide.shapes) - 2 for slide in deck.slides] == [6, 1] and plots[6].box == plots[0].box)
    place = np.array([s.box for s in plots[:6]])
    p.check('report: three columns and two equal rows, read from the left', np.allclose(np.ptp(place[:, 2:], 0), 0)
            and list(np.lexsort((place[:, 0], place[:, 1]))) == [*range(6)] and np.all(np.diff(place[:3, 0]) > place[0, 2])
            and np.allclose(place[:3, :2] + [0, place[3, 1] - place[0, 1]], place[3:, :2]) and place[3, 1] > place[0, 1] + place[0, 3]
            and np.allclose(place[2, 0] + place[2, 2], deck.page[0] - place[0, 0], atol=1e-5))
    p.check('report: the legend lies above the plots', all(slide.shapes[-1].alt == 'Dataset legend: baseline, coated' for slide in deck.slides))
    # The preview draws the same page inside a border.
    seen = np.array([[left, 1 - bottom - high, wide, high] for left, bottom, wide, high in frames])
    seen = (seen - [page[0], 1 - page[1] - page[3], 0, 0]) / [page[2], page[3], page[2], page[3]]
    matches('report: the preview shows the exported positions', seen, [np.divide(s.box, deck.page * 2) for s in plots[:6] + legends[:1]], 1e-6)
    red, green, blue = np.round(255 * np.array(to_rgb(heading.get_color())))
    p.check('report: the title has the color and size of the preview', titles[0].numbers[:3] == [heading.get_fontsize(), -1, red + 256 * green + 65536 * blue],
            titles[0].numbers)
    shares = [inked(s.image, plot, 1, fine, cut('coated', fine, 5, f)) for s, plot, f in zip(plots, drawn, SHARED)]
    p.check('report: the pictures show the exact curve', shares == [1] * 7, shares)
    opened = []
    QDesktopServices.openUrl = staticmethod(lambda url: opened.append(pathlib.Path(url.toLocalFile()).name) or True)
    click(ppt.open_presentation_button)
    p.text('report: opened file', opened)

with p.step('PNG images'):
    images = p.work / 'images'
    images.mkdir()
    p.files.append(images)
    click(ppt.export_images_button)
    finish_job('PNG images')
    folder, = images.iterdir()
    manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    listed = [entry['relative_path'] for slide in manifest['slides'] for entry in [*slide['plots'], slide['legend']]]
    p.check('PNG images: the list names every file', sorted(listed) == sorted(i.relative_to(folder).as_posix() for i in folder.rglob('*.png')))
    p.text('PNG images: files', ' / '.join(listed))
    p.text('PNG images: first entry', json.dumps(manifest['slides'][0]['plots'][0], sort_keys=True))
    p.text('PNG images: first legend', json.dumps(manifest['slides'][0]['legend'], sort_keys=True))
    p.value('PNG images: counts', [manifest['dpi'], manifest['slide_count'], manifest['plot_count'], len(listed)])
    in_report = [shape.image for slide in deck.slides for shape in slide.shapes if shape.image is not None]
    p.check('PNG images: the same pictures as in PowerPoint', len(listed) == len(in_report)
            and all(np.array_equal(imread(folder / path), image) for path, image in zip(listed, in_report)))

with p.step('PowerPoint report without a template'):
    office.running = True
    office.Presentations.append(Deck(office, "the user's own deck", (960., 540.), seeds=3))
    bundled = ppt.template_edit.text()
    ppt.template_edit.clear()
    set_up(['baseline'], 'azimuth_polar', f=[9.])
    click(ppt.build_preview_button)
    deck = export('polar report', reports / 'polar.pptx')
    (plot,), _, _ = record_deck('polar report', deck)
    p.value('polar report: picture', coarse(plot.image))
    p.check('polar report: north is up, azimuth runs clockwise and the curve is exact',
            inked(plot.image, drawn[0], 0, az, cut('baseline', az, 5, 9)) == 1, drawn[0].turn)
    p.check("polar report: the user's deck keeps its slides", len(office.Presentations[0].Slides) == 3)

with p.step('PowerPoint report on a team template'):
    ppt.template_edit.setText(bundled)
    team_template(p.work / 'Team.pptx', 'Team page', 'Team sweep')
    team_template(p.work / 'Twice.pptx', 'Team page', 'Team page')
    p.files.append(p.work / 'Team.pptx')
    click(ppt.template_edit.parent().findChild(QPushButton))
    ppt.frequency_layout_edit.setText('GRIM Report Master :: Team sweep')
    set_up(['baseline', 'coated'], 'frequency', 'VV and HH', az=45.)
    click(ppt.build_preview_button)
    check_powerpoint('check with the team template')
    deck = export('team report', reports / 'team.pptx')
    plots, legends, titles = record_deck('team report', deck)
    p.value('team report: pictures', [coarse(s.image) for s in plots])
    matches('team report: everything shrinks with the page', [s.box[:2] for s in legends], [[.76 * 54, 1.05 * 54]] * 2, 1e-6)
    shares = [inked(s.image, plot, 1, other, cut('coated', 45, 5, other, pol)) for s, plot, pol in zip(plots, drawn, ('VV', 'HH'))]
    p.check('team report: the pictures show the exact curve', shares == [1, 1], shares)
    pick(ppt.polarization_combo, 'HH')
    ppt.frequency_layout_edit.setText('GRIM Frequency Sweep')
    click(ppt.build_preview_button)
    check_powerpoint('check for a missing layout')
    export('missing layout', reports / 'never.pptx')
    ppt.template_edit.setText(str(p.work / 'Twice.pptx'))
    ppt.frequency_layout_edit.setText('Team page')
    click(ppt.build_preview_button)
    check_powerpoint('check for a layout name used twice')
    export('layout name used twice', reports / 'never.pptx')

with p.step('the template is open in PowerPoint'):
    # The user edits the template and hasn't saved. Neither the check nor a report may touch that window.
    team = (p.work / 'Team.pptx').resolve()
    ppt.template_edit.setText(str(team))
    ppt.frequency_layout_edit.setText('Team sweep')
    click(ppt.build_preview_button)
    mine = Deck(office, "the user's template", *read_template(team), path=team)
    mine.Slides[0].Shapes.AddTextbox(1, 100, 100, 200, 30)
    before = [len(slide.Shapes) for slide in mine.Slides]
    for name, act in (('check', lambda: check_powerpoint('check with an open template')),
                      ('report', lambda: export('report on an open template', reports / 'open.pptx'))):
        office.Presentations.append(mine)
        act()
        p.check(f'open template, {name}: it stays open with the unsaved changes', mine in office.Presentations
                and [len(slide.Shapes) for slide in mine.Slides] == before and mine.path == team and not mine.Saved)
        while mine in office.Presentations:
            office.Presentations.remove(mine)
    p.check('open template: the report is complete', [len(slide.shapes) for slide in pickle.loads((reports / 'open.pptx').read_bytes()).slides] == [3],
            [len(slide.shapes) for slide in pickle.loads((reports / 'open.pptx').read_bytes()).slides])
    ppt.template_edit.setText(str(p.work / 'Twice.pptx'))

with p.step('replacing a report'):
    set_up(['baseline'], 'azimuth_rect')
    for name, setting, text in (('missing template', ppt.template_edit, p.work / 'gone.pptx'), ('wrong template type', ppt.template_edit, p.work / 'baseline.grim'),
                                ('no output file', ppt.output_edit, ''), ('wrong output type', ppt.output_edit, reports / 'cuts.ppt')):
        ppt.template_edit.setText(bundled)
        ppt.output_edit.setText(str(reports / 'never.pptx'))
        setting.setText(str(text))
        click(ppt.build_preview_button)
        click(ppt.export_button)
        finish_job(name)
    ppt.template_edit.setText(bundled)
    ppt.frequency_layout_edit.setText('GRIM Frequency Sweep')
    click(ppt.build_preview_button)
    before = (reports / 'cuts.pptx').read_bytes()
    p.answer_yes = False
    export('replace answered with No', reports / 'cuts.pptx')
    p.answer_yes = True
    office.fault = 'The disk is full.'
    export('replace on a full disk', reports / 'cuts.pptx')
    p.check('replace: the old report survives No and a failure', (reports / 'cuts.pptx').read_bytes() == before)
    office.fault = ''
    p.check('replace: the new report has one slide', len(export('replace', reports / 'cuts.pptx').slides) == 1)
    (reports / 'cuts.pptx').rename(reports / 'moved.pptx')
    click(ppt.open_presentation_button)
    p.text('replace: opening a moved report', ppt.status_label.text())

# --- Recipes, Plotting, tab changes and dataset changes ----------------------------------------------
with p.step('recipes'):
    set_up(['baseline'], 'azimuth_rect', f=[9.])
    p.files.append(p.work / 'nine.report.json')
    click(ppt.save_report_recipe_button)
    set_up(['baseline', 'coated'], 'frequency', 'VV and HH')
    band(-60, 60, 90, interpolate=True)
    fix('y', -30, 20, 10)
    pick(ppt.legend_mode_combo, 'per_plot')
    ppt.deck_title_edit.setText('Nose sector')
    ppt.series_dataset_combo.setCurrentText('coated')
    pick(ppt.series_line_style_combo, ':')
    saved = preview('recipe as saved', pictures=True)
    p.files.append(p.work / 'nose')
    click(ppt.save_report_recipe_button)
    p.text('recipe: saved', ppt.status_label.text())
    p.text('recipe: file', distinct(json.loads((p.work / 'nose.report.json').read_text(encoding='utf-8'))))
    click(ppt.reset_series_style_button)
    ppt.azimuth_interpolate_check.setChecked(False)
    ppt.azimuth_percentile_spin.setValue(10)
    automatic_axes()
    pick(ppt.legend_mode_combo, 'master')
    ppt.deck_title_edit.setText('RCS Report')
    set_up(['turntable'], 'sector_stats')
    p.files.append(p.work / 'nose.report.json')
    click(ppt.load_report_recipe_button)
    p.text('recipe: loaded', ppt.status_label.text())
    p.check('recipe: the same report comes back', preview('recipe as loaded', pictures=True) == saved)
    ppt.recipe_current_datasets.setChecked(True)
    click(ppt.no_datasets_button)
    set_boxes(ppt.dataset_list, ['uneven'])
    p.files.append(p.work / 'nose.report.json')
    click(ppt.load_report_recipe_button)
    check_band('recipe on another dataset', 'uneven', preview('recipe on another dataset')[1:], uneven[np.abs(uneven) <= 60], 90, True)
    set_up(['coated'], 'azimuth_rect', f=[8.])
    p.files.append(p.work / 'nine.report.json')
    click(ppt.load_report_recipe_button)
    p.text('recipe: frequency that is not there', ppt.status_label.text())
    p.value('recipe: frequencies after the refusal', ppt.selected_frequencies())
    (p.work / 'other.report.json').write_text('{"schema": "something else"}', encoding='utf-8')
    p.files.append(p.work / 'other.report.json')
    click(ppt.load_report_recipe_button)
    p.text('recipe: foreign file', ppt.status_label.text())
    ppt.recipe_current_datasets.setChecked(False)
    automatic_axes()
    pick(ppt.legend_mode_combo, 'master')
    ppt.deck_title_edit.setText('RCS Report')


def row_of(name):
    return [window.table.item(row, 0).text() for row in range(window.table.rowCount())].index(name)


def choose(items, wanted):
    """Select values in one of Plotting's coordinate lists."""
    items.clearSelection()
    for i in range(items.count()):
        if items.item(i).data(Qt.ItemDataRole.UserRole) in wanted:
            items.item(i).setSelected(True)
    p.pump()


with p.step('copy the Plotting view'):
    show_tab('Plotting')
    window.table.clearSelection()
    window.table.selectRow(row_of('baseline'))
    p.pump()
    choose(window.list_pol, ['HH'])
    choose(window.list_elev, [5.])
    window.list_az.selectAll()
    # Plotting gives each frequency its own color, and a report has one color for each dataset.
    for name, wanted in (('two frequencies', [9., 10.]), ('one frequency', [9.])):
        choose(window.list_freq, wanted)
        click(window.btn_azimuth_rect)
        p.pump(lambda: (window.last_python_plot_spec or ' ')[0] == 'supported', what='the plot')
        show_tab('PPT')
        click(ppt.use_current_plot_button)
        p.text(f'copied plot: {name}', ppt.status_label.text())
        show_tab('Plotting')
    show_tab('PPT')
    matches('copied plot: exact levels', levels(preview('copied plot')), [cut('baseline', az, 5, 9)])
    automatic_axes()
    pick(ppt.legend_mode_combo, 'master')

with p.step('leave and return'):
    set_up(['baseline', 'coated'], 'azimuth_rect', 'VV', f=[10.])
    click(ppt.build_preview_button)
    show_tab('Plotting')
    show_tab('PPT')
    # Main asks for a new preview although nothing changed.
    p.value('return: preview kept, PowerPoint and PNG export offered',
            [ppt._preview_is_current, ppt.export_button.isEnabled(), ppt.export_images_button.isEnabled()])
    p.text('return: page', f'{ppt.page_label.text()} | {ppt.status_label.text()}')
    p.text('return: settings', settings())

with p.step('rename, remove and reload a dataset'):
    set_up(['baseline', 'coated'], 'frequency', az=45.)
    before = levels(preview('before removing'), 1)
    window.table.item(row_of('coated'), 0).setText('coating B')
    p.pump()
    preview('renamed')
    window.table.item(row_of('coating B'), 0).setText('coated')

    def remove():
        window.table.clearSelection()
        window.table.selectRow(row_of('coated'))
        click(window.btn_dataset_delete)
        return f'{" / ".join(entries(ppt.dataset_list, checked=True))} | {ppt.dataset_summary_label.text()} | {ppt.page_label.text()}'

    p.text('removed: datasets', remove())
    p.check('removed: the old preview cannot be exported', not ppt.export_button.isEnabled())
    p.files.append(p.work / 'nose.report.json')
    click(ppt.load_report_recipe_button)
    p.text('removed: recipe for both datasets', ppt.status_label.text())
    window.action_dataset_undo_delete.trigger()
    p.pump()
    p.text('restored: datasets', ' / '.join(entries(ppt.dataset_list, checked=True)))
    remove()
    window._handle_files_dropped([str(p.work / 'coated.grim')])
    p.pump(lambda: window.table.rowCount() == len(exact), what='the dataset to load again')
    show_tab('PPT')
    set_up(['baseline', 'coated'], 'frequency', az=45.)
    matches('reloaded: the same curve', levels(preview('reloaded'), 1), before)
    p.files.append(p.work / 'nose.report.json')
    click(ppt.load_report_recipe_button)
    p.text('reloaded: recipe for both datasets', ppt.status_label.text())
    automatic_axes()

# --- Reports from a script ---------------------------------------------------------------------------
with p.step('reports from a script'):
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.plotting import distribution_analysis
    from GRIM_Backend.reports.plot_data import build_azimuth_specs, build_elevation_specs, build_frequency_spec
    from GRIM_Backend.reports.statistics import build_statistical_specs
    grids = {name: RcsGrid.load(str(p.work / f'{name}.grim')) for name in exact}
    pair = [(name, grids[name]) for name in ('baseline', 'coated')]
    lower, = build_statistical_specs([('turntable', grids['turntable'])], frequencies=[9.], elevation=5., polarization='HH', kind='cdf')
    check_shares('script: cumulative distribution', lower, level('turntable', turn('turntable', 9)[1], 9), below=True)
    p.text('script: cumulative distribution labels', f'{lower.title} | {lower.x_label} | {lower.y_label}')

    def phase(name, *where):
        return np.degrees(np.angle(exact[name].field[np.ix_(*where)])).squeeze()

    spec, = build_azimuth_specs(pair, frequencies=[10.], elevation=5., polarization='VV', quantity='phase', angle_display_unit='rad')
    matches('script: phase of an azimuth cut', spec.series[0].y, phase('baseline', range(az.size), [2], [4], [0]), 1e-6)
    matches('script: azimuth in radians', spec.series[0].x, np.radians(az))
    spec = build_frequency_spec(pair[:1], azimuth=45., elevation=5., polarization='HH', quantity='phase', frequency_display_unit='MHz')
    matches('script: phase of a frequency sweep', spec.series[0].y, phase('baseline', at(az, 45), [2], range(8), [1]), 1e-6)
    matches('script: frequency in MHz', spec.series[0].x, 1e3 * exact['baseline'].f)
    # Weighting by azimuth gives each direction half the gap to its neighbors. Reports use equal weights instead.
    curve = distribution_analysis.prepare_curve(
        'uneven', grids['uneven'], (np.arange(uneven.size), np.array([1]), np.array([2]), np.array([1])), 'All selected coordinates',
        distribution_analysis.options({'exceedance': True, 'weighting': 'azimuth'}), scale='dbsm')
    found, arc = cut('uneven', uneven, 5, 9), np.gradient(uneven)
    arc[[0, -1]] /= 2
    matches('script: exceedance weighted by azimuth', curve['exceed'], [100 * arc[found >= v].sum() / arc.sum() for v in np.sort(found)])

    def reason(function, data, **options):
        try:
            function(data, **options)
        except ValueError as error:
            return str(error)
        return 'accepted'

    p.text('script: phase without phase', reason(build_azimuth_specs, [('turntable', grids['turntable'])], frequencies=[9.], elevation=5.,
                                                 polarization='HH', quantity='phase'))
    p.text('script: percentile of phase', reason(build_frequency_spec, pair, azimuth=None, elevation=5., polarization='HH',
                                                 quantity='phase', azimuth_band=(-10., 10.), azimuth_percentile=50.))
    p.text('script: band beyond the data', reason(build_frequency_spec, pair, azimuth=None, elevation=5., polarization='HH',
                                                  azimuth_band=(170., 190.), azimuth_percentile=50.))
    p.text('script: frequency between samples', reason(build_azimuth_specs, pair, frequencies=[9.], elevation=5., polarization='HH'))
    p.text('script: elevation cut of one angle', reason(build_elevation_specs, [('dense', grids['dense'])], frequencies=[8.], azimuth=0.,
                                                        polarization='HH'))

with p.step('folder scripts'):
    from GRIM_Backend.examples import plot_folder_azimuth_sweeps, plot_folder_frequency_sweeps
    study = p.work / 'study'
    study.mkdir()
    for name in ('baseline', 'coated'):
        (study / f'{name}.grim').write_bytes((p.work / f'{name}.grim').read_bytes())
    drawn.clear()
    made = [*plot_folder_azimuth_sweeps.run(study, output_folder=p.work / 'plots', frequencies=[10.], elevation=5., polarizations=['HH']),
            *plot_folder_frequency_sweeps.run(study, output_folder=p.work / 'plots', azimuth_band=(-60., 60.), percentile=90., elevation=5.,
                                              polarizations=['HH'])]
    p.text('folder scripts: files', ' / '.join(path.name for path in made))
    record_axes('folder scripts')
    record_drawn('folder scripts')
    p.value('folder scripts: pictures', [coarse(imread(path), 16) for path in made])
    p.check('folder scripts: the picture shows the exact curve', inked(imread(made[0]), drawn[0], 1, fine, cut('coated', fine, 5, 10)) == 1)


# --- The image imprinter -----------------------------------------------------------------------------
class Picture:
    """A picture on a slide. Cropping moves its edges and a locked aspect ratio ties its two sizes."""

    def __init__(self, name, *box, crop=(0, 0, 0, 0), refuses=''):
        self.__dict__.update(zip(('Left', 'Top', 'Width', 'Height'), map(float, box)))
        self.__dict__.update(zip(('CropLeft', 'CropTop', 'CropRight', 'CropBottom'), map(float, crop)))
        self.__dict__.update(Name=name, Type=13, LockAspectRatio=-1, Parent=Bag(SlideIndex=2), PictureFormat=self, refuses=refuses)

    def __setattr__(self, key, value):
        if key == self.refuses:
            raise RuntimeError(f'{key} is locked.')
        now = self.__dict__
        if key in ('Width', 'Height') and self.LockAspectRatio:
            now['Height' if key == 'Width' else 'Width'] *= value / now[key]
        if key.startswith('Crop'):
            across, change = key in ('CropLeft', 'CropRight'), value - now[key]
            now['Width' if across else 'Height'] -= change
            if key in ('CropLeft', 'CropTop'):
                now['Left' if across else 'Top'] += change
        now[key] = value

    def numbers(self):
        return [getattr(self, key) for key in ('Left', 'Top', 'Width', 'Height', 'CropLeft', 'CropTop', 'CropRight', 'CropBottom', 'LockAspectRatio')]


def imprint(tool):
    """Copy place, size and crop between pictures with the imprinter's own buttons."""
    def choose_shapes(*shapes):
        office.ActiveWindow = Bag(Selection=Bag(Type=2, ShapeRange=Items(shapes)))

    def press(button, name):
        click(button)
        p.text(f'imprinter: {name}', tool.status.text())

    office.ActiveWindow = Bag(Selection=Bag(Type=0))
    press(tool.btn_capture, 'nothing selected')
    one, two = Picture('plot 1', 40, 80, 300, 200, crop=(10, 0, 5, 20)), Picture('plot 2', 400, 90, 250, 150)
    choose_shapes(one, Bag(Type=17), Bag(Type=6, GroupItems=Items([two])))
    press(tool.btn_capture, 'two pictures and a text box')
    targets = [Picture(f'target {i}', 10 * i, 20, 120, 90, crop=(0, 3, 0, 0)) for i in range(3)]
    choose_shapes(*targets[:2])
    press(tool.btn_apply, 'two on two')
    matches('imprinter: pairs take place, size and crop', [t.numbers() for t in targets[:2]], [one.numbers(), two.numbers()])
    choose_shapes(*targets)
    tool.chk_location.setChecked(False)
    tool.chk_crop.setChecked(False)
    press(tool.btn_apply, 'size of one on three')
    p.value('imprinter: size of one on three', [t.numbers() for t in targets])
    p.check('imprinter: only the size changes', [t.numbers()[2:4] for t in targets] == [one.numbers()[2:4]] * 3
            and targets[2].numbers()[:2] == [20, 20])
    tool.chk_location.setChecked(True)
    before = [t.numbers() for t in targets]
    choose_shapes(*targets[:2], Picture('locked', 5, 5, 50, 50, refuses='Left'))
    press(tool.btn_apply, 'a locked picture')
    matches('imprinter: a failure changes nothing', [t.numbers() for t in targets], before)
    click(tool.btn_clear)
    p.text('imprinter: cleared', f'{tool.status.text()} | {tool.btn_capture.text()} | {tool.btn_apply.isEnabled()}')


with p.step('image imprinter'):
    from GRIM_Backend import run_image_imprinter
    office.calls.clear()

    def drive():
        tool = next(w for w in p.app().topLevelWidgets() if isinstance(w, image_imprinter.MainWindow))
        try:
            with p.step('imprinter buttons'):
                imprint(tool)
        finally:
            tool.close()
            p.app().quit()

    QTimer.singleShot(0, drive)
    p.value('imprinter: exit code', run_image_imprinter.main())
    p.text('imprinter: PowerPoint calls', ' > '.join(office.calls))

with p.step('close'):
    window.close()
    p.pump()
    p.check('close: the window closes', not window.isVisible())
    p.check('close: no temporary files are left', not list(temporary.iterdir()), [i.name for i in temporary.iterdir()])
p.finish()
