"""Every CSV that FREDDY can export, written from the real window, and what Excel makes of it.

    python freddy_tables.py CHECKOUT OUT FILES

Excel reads a CSV without the mark for UTF-8 at its start as Windows' own letters (cp1252): "WRONG" is a file without it that
has other letters than plain ones, or an explanation that Excel spreads over several columns.
"""
import csv
import io
import sys
from pathlib import Path

source = Path(__file__).resolve().parents[1] / 'UPD-178/in_window.py'
sys.argv[4:] = ['none']
exec(compile(source.read_text(encoding='utf-8').split("\nif 'layers' in wanted:")[0], str(source), 'exec'))
FIRST = (constant(4 - .4j, .1, inv_t_min_in=.05, inv_t_max_in=.15, inv_t_accuracy_in=.025), sheet(300.), constant(9 - 1.5j, .05, inv_t_min_in=.03, inv_t_max_in=.07, inv_t_accuracy_in=.01))
folder = p.work / 'exports'
folder.mkdir()


def comparison(mode, name):
    """The button "Export comparison CSV" of a results page."""
    p.files.append(str(folder / name))
    gui.analysis_panels[mode].export_action.trigger()
    p.pump()
    idle('the export')


with part('impedance'):
    page('Impedance')
    stack(*FIRST)
    for var, value in ((gui.f_start_var, 2), (gui.f_stop_var, 18), (gui.f_step_var, .5)):
        var.set(str(value))
    press(gui.compute_btn)
    export('Impedance', folder / 'impedance.csv')
    comparison('Impedance', 'impedance comparison.csv')
    enabled = [name for name in vars(gui) if name.endswith('uncertainty_var')]
    print('      switches of tolerances:', enabled, flush=True)
with part('tolerances'):
    text = source.read_text(encoding='utf-8')
    block = text[text.index("        report = p.work / 'cases_uncertainty.csv'"):].split('\n')[0]
    before_report = text[:text.index(block)].rstrip().split('\n')[-6:]
    print('\n'.join('      | ' + line.strip()[:170] for line in before_report), flush=True)
with part('off angle'):
    page('Off Angle')
    for var, value in ((gui.angle_f_start_var, 2), (gui.angle_f_stop_var, 18), (gui.angle_f_step_var, 1), (gui.angle_start_var, 0), (gui.angle_stop_var, 60), (gui.angle_step_var, 10)):
        var.set(str(value))
    press(gui.angle_compute_btn)
    export('Off Angle', folder / 'angle.csv')
    comparison('Off Angle', 'angle comparison.csv')
with part('thickness'):
    page('Thickness')
    study = gui.thickness_tab
    for name, value in dict(f_start=2, f_stop=18, f_step=1, a_start=0, a_stop=30, a_step=15, target=-10).items():
        field = study.fields[name]
        (field.setText if hasattr(field, 'setText') else field.setValue)(str(value) if hasattr(field, 'setText') else value)
    press(study.run_button)
    p.files.append(str(folder / 'thickness.csv'))
    study.export_csv()
    p.pump()
    idle('the export')
print('      messages:', told(), flush=True)

for path in sorted(folder.glob('*.csv')):
    data = path.read_bytes()
    marked = data.startswith(b'\xef\xbb\xbf')
    text = data.decode('utf-8-sig')
    odd = sorted({letter for letter in text if ord(letter) > 126})
    rows = list(csv.reader(io.StringIO(text)))
    spread = [row for row in rows if row and row[0].startswith('#') and len(row) > 1]
    say(marked or not odd, f'{path.name}: {len(rows)} rows, {"with" if marked else "without"} the mark, other letters: {" ".join(odd) or "none"}')
    if odd and not marked:
        shown = data.decode('cp1252', errors='replace')
        line = next(line for line in shown.split('\n') if any(letter in line for letter in 'ÂÎâÃ'))
        place = min(line.find(letter) for letter in 'ÂÎâÃ' if letter in line)
        print('      in Excel:', line[max(0, place - 70):place + 150].strip(), flush=True)
    if spread:
        say(False, f'{path.name}: {len(spread)} explanations spread over {[len(row) for row in spread]} columns')
print(f'=== {right} right, {wrong} wrong', flush=True)
leave(0)
