"""The method of the PO Solver tab for scripts that use the window.

Since UPD-283 the tab has one list, ``page.method``. Before it had two check boxes, ``page.round_body`` and
``page.full_wave``. These functions work with both, so that a script can compare the two versions.
A method is named as in the files: po, po_ghost, full_wave.
"""
_BOXES = {"po_ghost": "round_body", "full_wave": "full_wave"}


def chosen(page):
    """The method that the tab shows."""
    if hasattr(page, "method"):
        return page.method.currentData()
    return next((method for method, name in _BOXES.items() if getattr(page, name).isChecked()), "po")


def offered(page, method):
    """Whether the method can be chosen, and what its tooltip says."""
    if hasattr(page, "method"):
        item = page.method.model().item(page.method.findData(method))
        return item.isEnabled(), item.toolTip()
    if method == "po":
        return True, ""
    box = getattr(page, _BOXES[method])
    return box.isEnabled(), box.toolTip()


def choose(page, method):
    """Choose a method, as a click does. One that is gray is left. Returns the method that the tab shows then."""
    if hasattr(page, "method"):
        index = page.method.findData(method)
        if offered(page, method)[0]:
            page.method.setCurrentIndex(index)
            page.method.activated.emit(index)
    elif offered(page, method)[0]:                      # a click on a gray box does nothing, to the other one neither
        for each, name in _BOXES.items():
            box = getattr(page, name)
            if box.isChecked() != (each == method):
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
