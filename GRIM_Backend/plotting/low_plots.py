"""Labels and titles that fit a plot in a small window."""
from __future__ import annotations

from matplotlib import rcParams


def fit_labels(figure, renderer) -> None:
    """Shorten y labels to the height of the figure and titles to its width.

    With room enough they are as the plot set them.
    """
    height = 72.0 * float(figure.get_figheight())  # points, as letters, so for every screen scaling
    pair = getattr(figure, "_grim_compare_axes", ())
    if pair and all(axes in figure.axes for axes in pair):
        _fit_compare(*pair, low=height < 230.0)
    for axes in figure.axes:
        # It is centered on the axes, which the numbers and the label below them push up by half their height.
        _fit(axes.yaxis.label, "height", height - 32.0, renderer)
    fit_titles(figure, renderer)


def fit_titles(figure, renderer) -> bool:
    """Whether a title got smaller letters. It is centered on its axes, so ask again when the layout has moved them."""
    middles = [(axes.title, sum(axes.get_position().intervalx) / 2.0) for axes in figure.axes]
    if figure._suptitle is not None:
        middles.append((figure._suptitle, figure._suptitle.get_position()[0]))
    smaller = False
    for title, middle in middles:
        size = title.get_fontsize()
        room = 72.0 * float(figure.get_figwidth()) * 2.0 * min(middle, 1.0 - middle)
        _fit(title, "width", room - 6.0, renderer)
        smaller |= title.get_fontsize() < size
    return smaller


def _fit(text, side, room, renderer) -> None:
    """Give a text smaller letters if its ``side`` is longer than ``room`` points, and its own ones if not."""
    size = text.get_fontsize()
    normal, fitted = getattr(text, "_grim_sizes", (size, size))
    if size != fitted:  # The plot has set another one since.
        normal = size
    text.set_fontsize(fitted := normal)
    # Measured as it is drawn: small letters are fitted to the pixels, up to a tenth wider than their outlines.
    while fitted > 4.0 and (length := getattr(text.get_window_extent(renderer), side) * 72.0 / renderer.dpi) > room:
        text.set_fontsize(fitted := max(fitted * min(room / length, 0.99), 4.0))
    text._grim_sizes = normal, fitted


def _fit_compare(top, residual, *, low) -> None:
    """The y labels of the two plots would run into each other."""
    if low == getattr(residual, "_grim_low", False):
        return
    residual._grim_low = low
    for axes, normal in ((top, rcParams["axes.labelsize"]), (residual, 8)):
        axes.yaxis.label.set_fontsize(8 if low else normal)
        axes.tick_params(axis="y", labelsize=7 if low else rcParams["ytick.labelsize"])
    label, words = residual.yaxis.label, ("Difference ", "Diff.\n")
    label.set_text(label.get_text().replace(words[not low], words[low]))
