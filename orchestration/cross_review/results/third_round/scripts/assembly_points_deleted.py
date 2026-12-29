import sys; from assembly_window import *
import traceback
def attempt(title,f):
    try: f(); settle(); state(title)
    except Exception as e: say(title,"->",type(e).__name__,str(e)[:200].replace(str(work),""))
try:
    picker(panel.base_picker,work/"rocket.grim"); picker(panel.surface_picker,work/"rocket.stl")
    add_part("fastener.csv","fastener"); save_as("A.assembly.json"); state("1. new vehicle saved as A")
    (work/"A.assembly.points.csv").unlink(); say("   A.assembly.points.csv is deleted")
    save(); state("2. Save"); say("  ",listing())
    say("   build:",build())
    attempt("3. read fastener.csv again",lambda: panel.use_points("point","fastener",str(work/"fastener.csv")))
    attempt("4. add the seam",lambda: add_line("seam.csv","seam"))
    save(); state("5. Save"); say("  ",listing())
    attempt("6. remove the fastener",lambda: panel.remove_vehicle_feature("point","fastener"))
    save_as("D.assembly.json"); state("7. Save as D"); say("  ",listing())
    say("message:",panel.next_step_label.text())
except BaseException: traceback.print_exc(file=sys.stdout)
say("dialogs:",*p.dialogs[-6:],"problems:",*[x["where"]+": "+x["error"] for x in p.problems],sep="\n   ")
leave(0)
