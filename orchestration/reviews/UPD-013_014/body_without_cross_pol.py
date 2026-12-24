"""Add a wing to a body that holds only VV and HH: main's wing tool did it, and so does the function behind GHOST Line Expansion."""
from kit import *
body_file('two.grim', pols=('VV', 'HH'))
ROOT, TIP = (.2001, -.2, .03), (.5, -.1, .03)
wing('wing.grim', [dict(geometry='rod.geo', root=ROOT, tip=TIP, normal=(0, 0, 1))], body_grim='two.grim')
print('expand_wing_sections: added')
panel, space = open_tab()
browse(panel.base_picker, 'two.grim')
choose(panel.coordinate_units, 'inches')
add_wing(ROOT, TIP)
print('tab, next step:', panel.next_step_label.text())
try:
    build('vehicle.grim')
    print('tab: built')
except Exception as error:
    print('tab: refused:', str(error)[:200].replace(str(p.work), ''))
problems()
