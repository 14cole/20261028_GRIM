"""The method of the PO Solver tab for scripts that use the window.

Since UPD-284 Full wave has a tab of its own, and one class makes the page of either tab. UPD-283 had one
list for all three methods, ``page.method``, and before it there were two check boxes, ``page.round_body``
and ``page.full_wave``. These functions work with all of them, so that a script can compare two versions.
A method is named as in the files: po, po_ghost, full_wave.
"""
_BOXES = {"po_ghost": "round_body", "full_wave": "full_wave"}


def new_page(method="po", settings=None, solving=None):
    """A page that offers this method, in whichever version is loaded, without a main window."""
    from GRIM_Backend.po import workspace
    if hasattr(workspace, "SolverWorkspace"):
        page = workspace.SolverWorkspace(settings=settings, full_wave=method == "full_wave", solving=solving)
    else:
        page = workspace.PoSolverWorkspace(settings=settings)
    return page


def new_tab(method="po", settings=None, solving=None):
    """The tab that offers this method, as the main window makes it. Its page loads when it is shown."""
    from GRIM_Backend.po import tab
    if hasattr(tab, "SolverTab"):
        return tab.SolverTab(settings=settings, full_wave=method == "full_wave", solving=solving)
    return tab.PoSolverTab(settings=settings)


def tab_in(window, method="po"):
    """The tab of GRIM's main window that offers this method."""
    return window.full_wave if method == "full_wave" and hasattr(window, "full_wave") else window.po_solver


def chosen(page):
    """The method that the tab shows."""
    if hasattr(page, "method"):
        return page.method.currentData()
    return next((method for method, name in _BOXES.items() if hasattr(page, name) and getattr(page, name).isChecked()), "po")


def offered(page, method):
    """Whether the method can be chosen, and what its tooltip says."""
    if hasattr(page, "method"):
        index = page.method.findData(method)
        if index < 0:
            return False, "another tab"
        item = page.method.model().item(index)
        return item.isEnabled(), item.toolTip()
    if method == "po":
        return True, ""
    box = getattr(page, _BOXES[method], None)           # full wave is there since UPD-274
    return (box.isEnabled(), box.toolTip()) if box is not None else (False, "not in this version")


def choose(page, method):
    """Choose a method, as a click does. One that is gray is left. Returns the method that the tab shows then."""
    if hasattr(page, "method"):
        index = page.method.findData(method)
        if offered(page, method)[0]:
            page.method.setCurrentIndex(index)
            page.method.activated.emit(index)
    elif offered(page, method)[0]:                      # a click on a gray box does nothing, to the other one neither
        for each, name in _BOXES.items():
            box = getattr(page, name, None)
            if box is not None and box.isChecked() != (each == method):
                box.click()
    return chosen(page)


class _Box:
    """Acts as one of the two check boxes that stood in the tab before the list."""
    def __init__(self, page, method):
        self.page, self.method = page, method

    def isChecked(self):
        return chosen(self.page) == self.method

    def isEnabled(self):
        return offered(self.page, self.method)[0]

    def toolTip(self):
        return offered(self.page, self.method)[1]

    def setChecked(self, on):
        if bool(on) != self.isChecked():
            self.page.method.setCurrentIndex(self.page.method.findData(self.method if on else "po"))

    def click(self):
        choose(self.page, "po" if self.isChecked() else self.method)


def with_boxes(page):
    """Give the tab with the list the names of the two check boxes, for scripts that were written for them."""
    if hasattr(page, "method"):
        for method, name in _BOXES.items():
            setattr(page, name, _Box(page, method))
    return page
