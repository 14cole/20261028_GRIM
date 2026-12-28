"""Every CSV of FREDDY for random stacks, exported from the real window in two versions and compared.

    python reports.py CHECKOUT OUT FILES SEED…          exports into OUT/SEED
    python reports.py same OLD NEW                      compares two such folders

The files for solvers (IBC and angle CSV) must be the same byte for byte. In the reports the text must be the same, but for the
commas in the notes, and each number must be the old one rounded to 12 digits.
"""
import csv
import io
import random
import re
import sys
from pathlib import Path


def cells(path):
    data = path.read_bytes()
    return data, list(csv.reader(io.StringIO(data.decode('utf-8-sig'), newline='')))


def number(text):
    try:
        return float(text)
    except ValueError:
        return None


def plain(text, folder):
    """Without the folders of the two versions."""
    text = text.replace(str(folder), '').replace(str(folder.resolve()), '').replace('\r\n', '\n')    # Windows also has short names
    return re.sub(r'[^;,|\n]*[\\/]tools[\\/]FREDDY[\\/]materials[\\/]', '', text)


def same(old, new):
    names = [sorted(str(f.relative_to(folder)) for f in folder.rglob('*.csv')) for folder in (old, new)]
    if names[0] != names[1]:
        print('WRONG other files:', sorted(set(names[0]) ^ set(names[1])))
    count = dict(solver=0, reports=0, numbers=0, notes=0, texts=0, wrong=0)
    worst = longest = 0.

    def wrong(name, text):
        count['wrong'] += 1
        if count['wrong'] <= 12:
            print(f'WRONG {name}: {text}')

    for name in sorted(set(names[0]) & set(names[1])):
        (data, before), (data_, after) = cells(old / name), cells(new / name)
        report = 'comparison' in name or 'uncertainty' in name or 'thickness' in name
        if not report:
            count['solver'] += 1
            if data != data_ or not data.isascii():
                wrong(name, 'the file for solvers is not the same')
            continue
        count['reports'] += 1
        if not data_.startswith(b'\xef\xbb\xbf') or data_.count(b'\xef\xbb\xbf') != 1:
            wrong(name, 'the mark is missing, or there twice')
        while before and before[0][0].startswith('#'):               # the notes: one cell each, without a number torn apart
            text = ','.join(before.pop(0))
            row = after.pop(0)
            expected = re.sub(r'(?<=\d),(?=\d{3}(?!\d))', '', text).replace(',', ';')
            count['notes'] += 1
            if row != [expected]:
                wrong(name, f'note {row} instead of {expected!r}')
        if len(before) != len(after):
            wrong(name, f'{len(before)} and {len(after)} rows')
        for line, (a, b) in enumerate(zip(before, after)):
            if len(a) != len(b):
                wrong(name, f'row {line}: {len(a)} and {len(b)} columns')
            for x, y in zip(a, b):
                value, value_ = number(x), number(y)
                if value is None or value_ is None:
                    count['texts'] += 1
                    if plain(x, old) != plain(y, new):
                        wrong(name, f'row {line}: {x[:80]!r} and {y[:80]!r}')
                    continue
                count['numbers'] += 1
                digits = len(re.sub(r'e.*|\D', '', y.lower()).lstrip('0'))
                longest = max(longest, digits)
                if digits > 12 or not (value == value_ or value != value and value_ != value_ or value_ == float(f'{value:.12g}')):
                    wrong(name, f'row {line}: {x} and {y}')
                elif value == value and abs(value) not in (0., float('inf')):
                    worst = max(worst, abs(value_ - value) / abs(value))
    print(f'=== {count["solver"]} files for solvers, {count["reports"]} reports with {count["numbers"]} numbers, {count["texts"]} texts and '
          f'{count["notes"]} notes: {count["wrong"]} wrong; largest difference {worst:.1e} of the value, at most {longest:.0f} digits', flush=True)
    return count['wrong']


if sys.argv[1] == 'same':
    sys.exit(bool(same(Path(sys.argv[2]), Path(sys.argv[3]))))

seeds, target = [int(seed) for seed in sys.argv[4:]], Path(sys.argv[2]).resolve()
source = Path(__file__).resolve().parents[1] / 'UPD-178/in_window.py'
sys.argv[4:] = ['none']
exec(compile(source.read_text(encoding='utf-8').split("\nif 'layers' in wanted:")[0], str(source), 'exec'))
from PySide6.QtWidgets import QComboBox


def comparison(mode, path):
    """The button "Export comparison CSV", for the curves that the page shows (nominal or with bounds)."""
    p.files.append(str(path))
    gui.analysis_panels[mode].export_action.trigger()
    p.pump()
    idle('the export')
    p.files.clear()


def fill(values):
    for var, value in values.items():
        var.set(value if isinstance(value, (bool, str)) else str(value))


for seed in seeds:
    draw = random.Random(seed)
    folder = target / str(seed)
    folder.mkdir(parents=True, exist_ok=True)
    layers = []
    for _ in range(draw.randint(1, 4)):
        kind = draw.choice(['constant', 'constant', 'constant', 'sheet', 'table'])
        inches = round(draw.uniform(.01, .25), 3)
        ranges = dict(inv_t_min_in=round(.8 * inches, 4), inv_t_max_in=round(1.2 * inches, 4), inv_t_accuracy_in=round(.1 * inches, 4))
        if kind == 'constant':
            loss = draw.choice([0., .0004, .02, .4, 2.5])
            layers.append(constant(complex(round(draw.uniform(1.1, 12), 2), -loss), inches, complex(draw.choice([1, 1, 1.5, 2.2]), -draw.choice([0, 0, .3])), **ranges))
        elif kind == 'sheet':
            layers.append(sheet(round(draw.uniform(30, 1200), 1)))
        else:
            layer = table_layer(draw.choice(['high_permittivity', 'lossy_dielectric', 'low_loss', 'magnetic_loss']), inches)
            for name, value in ranges.items():
                setattr(layer, name, value)
            layers.append(layer)
    if all(layer.is_sheet for layer in layers):
        layers.append(constant(3 - .1j, .06, inv_t_min_in=.05, inv_t_max_in=.07, inv_t_accuracy_in=.01))
    with part(f'seed {seed}: {len(layers)} layers'):
        page('Impedance')
        stack(*layers)
        fine = draw.random() < .3
        tolerances = dict(zip(('t', 'eps', 'mu'), (draw.choice([0, 2.5, 5, 10]), draw.choice([2, 5, 7.5]), draw.choice([0, 5]))))
        fill({gui.f_start_var: 2, gui.f_stop_var: 18, gui.f_step_var: .01 if fine else draw.choice([.25, .5, 1]),
              gui.backing_var: draw.choice(['pec', 'pec', 'air']), gui.uncertainty_var: draw.random() < .8,
              gui.unc_t_pct_var: tolerances['t'], gui.unc_eps_pct_var: tolerances['eps'], gui.unc_mu_pct_var: tolerances['mu']})
        press(gui.compute_btn)
        export('Impedance', folder / 'ibc.csv')
        comparison('Impedance', folder / 'ibc comparison.csv')
        page('IBC Batch')
        bulk = [i for i, layer in enumerate(layers) if not layer.is_sheet]
        gui.ibc_batch_layer_combo.setCurrentIndex(min(draw.randrange(len(bulk)), gui.ibc_batch_layer_combo.count() - 1))
        fill({gui.f_step_var: .5, gui.ibc_batch_start_var: .02, gui.ibc_batch_stop_var: .06, gui.ibc_batch_step_var: draw.choice([.01, .02]),
              gui.ibc_batch_output_dir_var: str(folder), gui.ibc_batch_prefix_var: 'batch'})
        p.pump()
        press(gui.ibc_batch_export_btn)
        comparison('IBC Batch', folder / 'batch comparison.csv')
        page('Off Angle')
        fill({gui.angle_f_start_var: 2, gui.angle_f_stop_var: 18, gui.angle_f_step_var: 1, gui.angle_start_var: 0, gui.angle_stop_var: 60,
              gui.angle_step_var: draw.choice([10, 7.5]), gui.angle_uncertainty_var: draw.random() < .5})
        press(gui.angle_compute_btn)
        export('Off Angle', folder / 'angle.csv')
        comparison('Off Angle', folder / 'angle comparison.csv')
        page('Thickness')
        study = gui.thickness_tab
        for name, value in dict(f_start=2, f_stop=18, f_step=2, a_start=0, a_stop=30, a_step=15, target=-10).items():
            field = study.fields[name]
            (field.setText if hasattr(field, 'setText') else field.setValue)(str(value) if hasattr(field, 'setText') else value)
        press(study.run_button)
        p.files.append(str(folder / 'thickness.csv'))
        study.export_csv()
        p.pump()
        idle('the export')
    told()
    print(f'      {len(list(folder.glob("*.csv")))} files', flush=True)
print(f'=== {right} right, {wrong} wrong', flush=True)
leave(0)
