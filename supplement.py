# Appended only to a private copy of cases.py for the extra controls.
original_make=make
alternative={'notchDense':('notch',3.),'notch10rich':('notch10',6.),'magnet10rich':('magnet10',6.)}
def make(root,case):
    if case not in alternative:return original_make(root,case)
    old,cap=alternative[case]
    snap,path,units,ghz,_,degree=original_make(root,old)
    return snap,path,units,ghz,cap,degree
