"""Exercise the real Solver tab without starting compute-heavy work."""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree / "tools/GHOST"))
from PySide6.QtWidgets import QApplication
from ghost_backend.ui.solver import SolverTab


def choose(combo, value):
    index = combo.findData(value)
    assert index >= 0, (value, combo.count())
    combo.setCurrentIndex(index)


def states():
    app = QApplication.instance() or QApplication([])
    t = SolverTab()
    t.show()
    t.resize(1000, 760)
    app.processEvents()
    m, b = t.twod_options_widget, t.bistatic_options_widget
    t.btn_tools.click()
    choose(t.cmb_scatter_mode, "bistatic")
    assert t.cmb_mesh_workflow.currentData() == "check"
    assert not b.factorization.isVisibleTo(t) and t.lbl_linear_solver.isVisibleTo(t)
    req = t._capture_run_setup()
    assert req["mesh_certification"] and req["execution_options"]["factorization"] == "dense"

    choose(t.cmb_mesh_workflow, "single")
    assert b.factorization.isVisibleTo(t) and not t.lbl_linear_solver.isVisibleTo(t)
    assert not b.mesh.isVisibleTo(t)
    assert [b.factorization.itemData(i) for i in range(b.factorization.count())] == ["dense", "compressed"]
    assert b.factorization.currentData() == "dense"
    choose(b.factorization, "compressed")
    for p in (1, 2, 3):
        choose(b.order, p)
        req = t._capture_run_setup()
        opts = req["execution_options"]
        assert not req["mesh_certification"]
        assert (opts["factorization"], opts["basis_order"], opts["mesh_strategy"]) == ("compressed", p, "global")
        assert req["lu_precision"] == "double" and req["solver_method"] == "direct"

    choose(b.density_mode, "panels_per_primitive")
    b.panels_per_primitive.setValue(23)
    saved = b.value()
    b.set_value({})
    assert b.factorization.currentData() == "dense"
    b.set_value(saved)
    assert b.value() == saved
    try:
        b.set_value(dict(saved, factorization="automatic"))
    except ValueError:
        pass
    else:
        raise AssertionError("unsupported automatic selection restored")
    assert b.value() == saved
    choose(t.cmb_mesh_workflow, "check")
    req = t._capture_run_setup()
    assert not b.factorization.isVisibleTo(t) and t.lbl_linear_solver.isVisibleTo(t)
    assert req["mesh_certification"] and req["execution_options"]["factorization"] == "dense"
    assert req["execution_options"]["basis_order"] == 1 and "panels_per_primitive" not in req
    choose(t.cmb_mesh_workflow, "single")
    assert b.factorization.isVisibleTo(t) and not t.lbl_linear_solver.isVisibleTo(t)
    assert b.value() == saved

    choose(t.cmb_scatter_mode, "monostatic")
    assert m.factorization.currentData() == "automatic" and not b.factorization.isVisibleTo(t)
    assert t._capture_run_setup()["execution_options"]["factorization"] == "automatic"
    choose(m.factorization, "dense")
    choose(t.cmb_solver_kind, "bor")
    assert not b.factorization.isVisibleTo(t)
    assert "bor_options" in t._capture_run_setup()
    choose(t.cmb_solver_kind, "2d")
    assert t._capture_run_setup()["execution_options"]["factorization"] == "dense"
    choose(t.cmb_scatter_mode, "bistatic")
    assert b.value() == saved and b.factorization.isEnabled()
    t._set_solving_state(True)
    assert not b.factorization.isEnabled() and not b.order.isEnabled()
    t._set_solving_state(False)
    assert b.factorization.isEnabled() and b.order.isEnabled()
    req = t._capture_run_setup()
    assert req["panels_per_primitive"] == 23 and req["execution_options"]["factorization"] == "compressed"
    t.close()
    app.processEvents()
    print(json.dumps({"status":"passed","options":["dense","compressed"],"orders":[1,2,3],
                      "defaults":{"checked":"dense","fixed":"dense"},"restore":saved,
                      "busy_controls_disabled":True,"separate_monostatic_BoR":True}))


if __name__ == "__main__":
    states()
